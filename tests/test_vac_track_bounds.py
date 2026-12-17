"""Invented exact bounds for native capture and characteristic trace positions."""
import copy,pathlib,sys,unittest
sys.path[:0]=[str(pathlib.Path(__file__).resolve().parents[1]/'tools/report-vfr'),str(pathlib.Path(__file__).parent)]
from vac_track_geometry import simplify,simplify_sections,Budget,MAX_POINTS
from vac_track_metadata import masks,MAX_MASKS
from vac_trace_capture import read as capture
from test_vac_drawn_tracks import line,word,SHA
from test_vac_arrow_path_turns import dart

class Bounds(unittest.TestCase):
 def test_15_characteristic_positions_exact_and_one_more_source_is_simplified(self):
  pts=[[i,10*(i%2)] for i in range(15)];self.assertEqual(len(simplify(pts)['points']),15)
  pts.append([15,10]);r=simplify(pts);self.assertEqual(len(r['points']),15);self.assertEqual(r['points'][-1],pts[-1]);self.assertFalse(r['withinTolerance'])
 def test_multisection_budget_is_total_not_15_per_section(self):
  s=[[[j*20+i,10*(i%2)] for i in range(8)] for j in range(2)];r=simplify_sections(s);self.assertEqual(sum(map(len,r['sections'])),15)
  self.assertTrue(simplify_sections([[[0,i],[1,i]] for i in range(7)])['drawable']);self.assertFalse(simplify_sections([[[0,i],[1,i]] for i in range(8)])['drawable'])
 def test_sample_bound_exact_and_over(self):
  self.assertEqual(simplify([[i/3,0] for i in range(MAX_POINTS)])['sourcePointCount'],MAX_POINTS)
  with self.assertRaises(ValueError):simplify([[0,0]]*(MAX_POINTS+1))
 def test_every_work_comparison_is_counted_at_exact_limit(self):
  b=Budget(10);b.charge(10)
  with self.assertRaises(ValueError):b.charge()
 def test_source_masks_exact_and_one_over(self):
  captions=[{'id':str(i),'box':[0,0,5,5],'wordIds':[i],'text':'DEP'} for i in range(MAX_MASKS)];fragments=[{'closed':False,'points':[[1,1],[9,9]]}]
  self.assertEqual(len(masks(captions,[],fragments,Budget())),MAX_MASKS)
  with self.assertRaises(ValueError):masks(captions+[captions[0]],[],fragments,Budget())
 def run_capture(self,objects):return capture(objects,[],'VISUAL LANDING',sha256=SHA,page=1,size=[500,500],kind='VAC',styles='published')
 def test_irrelevant_darts_spend_work_without_spending_associated_arrow_quota(self):
  objects=[line('L0',[20,100],[200,100])]+[dart('C'+str(i),[100,200],[1,0]) for i in range(100)]
  r=self.run_capture(objects);self.assertEqual(r['captureStats']['examinedDarts'],100);self.assertEqual(r['captureStats']['associatedDarts'],0);self.assertGreater(r['captureStats']['work'],100)
 def test_64_associated_arrowheads_exact_65_refused(self):
  objects=[line('L0',[20,100],[200,100])]+[dart('C'+str(i),[100,100],[1,0]) for i in range(64)]
  self.assertEqual(self.run_capture(objects)['captureStats']['associatedDarts'],64)
  with self.assertRaises(ValueError):self.run_capture(objects+[dart('C64',[100,100],[1,0])])
 def test_6000_source_objects_exact_and_over(self):
  objects=[dict(ref='C'+str(i),path=[],stroke=False,fill=False) for i in range(6000)];self.assertEqual(self.run_capture(objects)['stats']['objects'],6000)
  with self.assertRaises(ValueError):self.run_capture(objects+[dict(ref='C6000',path=[])])
 def test_source_commands_exact_and_over(self):
  objects=[dict(ref='C'+str(i),path=[['m',[0,0]]]*500,stroke=False,fill=False) for i in range(500)];self.assertEqual(self.run_capture(objects)['stats']['sourceCommands'],250000)
  objects[-1]['path'].append(['m',[0,0]])
  with self.assertRaises(ValueError):self.run_capture(objects)
 def test_eligible_thin_dash_bound_and_wrong_cycle(self):
  for width,count in [(.45,1),(.65,1),(.44999,0),(.65001,0)]:
   import vac_trace_geometry as T
   o=line('L0',[20,100],[200,100],width=width,dash=[4,2]);r=T.read([o],[],'VISUAL LANDING',sha256=SHA,page=1,size=[500,500],kind='VAC',styles='published',stroke_family='thin-dash');self.assertEqual(len(r['fragments']),count)

if __name__=='__main__':unittest.main()
