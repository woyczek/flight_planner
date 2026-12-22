"""Invented source VFR chart strokes, closed source crop and native arrows."""
import builtins,copy,json,pathlib,sys,unittest
from unittest.mock import patch
ROOT=pathlib.Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'tools'),str(ROOT/'tools/report-vfr')]
import enr_vfr_chart as R
SHA='a'*64

def scene():
 def path(i,commands,fill=0):return {'object':i,'commands':commands,'dashPt':[],'stroke_rgba':[35,31,32,255],'fill_rgba':[35,31,32,255],'widthPt':1.4,'stroke':not fill,'fillRule':fill}
 n={'schema':1,'sha256':SHA,'page':1,'sizePt':[200,200],'labels':[],'paths':[path(1,[['m',[20,60]],['l',[100,60]]]),path(2,[['m',[104,60]],['l',[94,64]],['l',[96,60]],['l',[94,56]],['l',[104,60]]],1)]}
 w={'sha256':SHA,'page':1,'words':[{'text':'VFR ROUTES','box':[20,0,180,10]},{'text':'22 JAN 2032','box':[120,10,180,18]}]}
 return n,w
class EnrVfrChart(unittest.TestCase):
 def read(self,n,w):return R.read(n,w,sha256=SHA,page=1,map_box=[10,20,180,180])
 def test_source_geometry_direction_date_and_no_guessed_georeference(self):
  n,w=scene();r=self.read(n,w);self.assertEqual(len(r['routes']),1);t=r['routes'][0];self.assertEqual(t['direction'],'F');self.assertEqual(t['pointsPdf'],[[20,60],[100,60]]);self.assertIsNone(t['geometry']);self.assertTrue(r['requiresReview']);self.assertEqual(r['chartRevision'],'2032-01-22');self.assertIsNone(r['cycle']);self.assertEqual(t['source']['arrows'],[2])
 def test_reverse_arrow_is_not_pdf_painting_order(self):
  n,w=scene();n['paths'][0]['commands'].reverse();n['paths'][0]['commands']=[['m',[100,60]],['l',[20,60]]];self.assertEqual(self.read(n,w)['routes'][0]['direction'],'B')
 def test_plain_line_or_other_ink_is_not_a_published_route(self):
  n,w=scene();n['paths'].pop();self.assertEqual(self.read(n,w)['routes'],[])
  n,w=scene();n['paths'][0]['stroke_rgba']=[100,100,100,255];self.assertEqual(self.read(n,w)['routes'],[])
 def test_foreign_source_unknown_heading_and_bad_crop_refuse(self):
  n,w=scene();w['sha256']='b'*64
  with self.assertRaises(ValueError):self.read(n,w)
  n,w=scene();w['words'][0]['text']='AIRPORT DIAGRAM'
  with self.assertRaises(ValueError):self.read(n,w)
  n,w=scene()
  with self.assertRaises(ValueError):R.read(n,w,sha256=SHA,page=1,map_box=[0,0,201,200])
 def test_no_bridge_between_native_subpaths(self):
  n,w=scene();n['paths'][0]['commands']=[['m',[20,60]],['l',[40,60]],['m',[80,60]],['l',[100,60]]];r=self.read(n,w);self.assertEqual(r['routes'][0]['pointsPdf'],[[80,60],[100,60]])
 def test_same_input_replays_without_file_or_base_reads(self):
  n,w=scene();saved=copy.deepcopy([n,w]);a=self.read(n,w)
  with patch.object(builtins,'open',side_effect=AssertionError('IO')):self.assertEqual(self.read(n,w),a)
  self.assertEqual([n,w],saved)
 def test_result_budget_exact_and_one_under(self):
  n,w=scene();r=self.read(n,w);length=len(json.dumps(r,ensure_ascii=False,separators=(',',':')))
  with patch.object(R,'MAX_OUTPUT',length):self.read(n,w)
  with patch.object(R,'MAX_OUTPUT',length-1):
   with self.assertRaises(ValueError):self.read(n,w)
if __name__=='__main__':unittest.main()
