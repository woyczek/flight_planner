"""Invented independently framed embedded map and transport checks."""
import copy,pathlib,sys,unittest
ROOT=pathlib.Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'tools'),str(ROOT/'tools/report-vfr'),str(ROOT/'tests')]
import vac_auto as A
from test_vac_triangle_references import panel

class EmbeddedPanel(unittest.TestCase):
 def test_local_divider_and_legend_prove_independent_frame(self):
  p=panel();saved=copy.deepcopy(p.__dict__);box=A.embedded_drawings(p,[40,100,390,470],p.chars);self.assertEqual(box,[[40.3,100.3,209.7,239.7]]);self.assertEqual(p.__dict__,saved)
  self.assertEqual(box,A.embedded_drawings(p,[40,100,390,470],p.chars))
 def test_missing_legend_wrong_border_or_ink_does_not_blank(self):
  for field in ('text','border','ink'):
   p=panel()
   if field=='text':p.chars[0]['text']='Invented operational instructions'
   if field=='border':p.curves[0]['path'][0][1][0]=60
   if field=='ink':p.curves[0]['stroking_color']=[0,1,0]
   self.assertFalse(A.embedded_drawings(p,[40,100,390,470],p.chars))
 def test_inside_and_crossing_removed_outside_preserved(self):
  box=[40,100,210,240];self.assertTrue(A.crosses_blank([[70,120],[100,130]],[box]));self.assertTrue(A.crosses_blank([[10,150],[250,150]],[box]));self.assertFalse(A.crosses_blank([[220,110],[250,150]],[box]))
 def test_single_blank_creates_separate_uncalibrated_chart_card(self):
  import aero_chart_local as L
  box=[40,100,210,240];e={'sha256':'a'*64,'page':1,'aerodrome':'ZZZZ','title':'Invented source','titleFrom':'source','genreFrom':'source','state':'ready','cycle':None};frames={}
  result=L.plan_entry(e,{'cal':{'blank':[box]},'size':[500,600]},[],frames)
  self.assertEqual(result['drawing'],'plan');self.assertIsNone(result['georef']);self.assertEqual(result['why'],'no-thresholds');self.assertTrue(frames)

 def test_candidate_budget_exact_then_one_more_refuses_whole(self):
  p=panel();p.curves*=16;self.assertTrue(A.embedded_drawings(p,[40,100,390,470],p.chars));p.curves.append(copy.deepcopy(p.curves[0]));self.assertFalse(A.embedded_drawings(p,[40,100,390,470],p.chars))

 def test_parent_revalidates_corner_mask_without_allowing_arbitrary_map_erasure(self):
  import aero_chart_local as L
  frame=[40,100,390,470];box=[40.3,100.3,209.7,239.7]
  L.check_blank(frame,[box],[500,600])
  for bad in ([50,100.3,210,240],[40.3,110,210,240],[40,100,390,470],[30,100,210,240]):
   with self.assertRaises(L.A.Refused):L.check_blank(frame,[bad],[500,600])

if __name__=='__main__':unittest.main()
