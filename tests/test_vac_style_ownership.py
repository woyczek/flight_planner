"""A style is source evidence, never a universal aircraft-type code."""
import pathlib,sys,unittest
sys.path[:0]=[str(pathlib.Path(__file__).parent)]
from test_vac_drawn_tracks import inputs,line,word,M
class StyleOwnership(unittest.TestCase):
 def test_unlabelled_dashed_and_dash_dot_do_not_invent_an_aircraft_family(self):
  for cycle in ([4,2],[5,2,1,2]):
   r=M.read(**inputs([line('L0',[20,100],[180,100],dash=cycle)]))
   self.assertEqual(len(r['traces']),1);meta=r['traces'][0]['metadata'];self.assertEqual(meta['aircraftTypes'],['all']);self.assertEqual(meta['aircraftBasis'],'none')
 def test_legend_applies_to_matching_cycle_width_and_ink_only(self):
  objects=[line('L0',[20,20],[50,20],dash=[4,2]),line('L1',[20,100],[180,100],dash=[4,2]),line('L2',[20,160],[180,160],dash=[6,3])]
  r=M.read(**inputs(objects,[word('Home based ULM',[54,15,115,23])]))
  by={t['source']['fragments'][0]:t for t in r['traces']};self.assertEqual(by['L1:0']['metadata']['aircraftTypes'],['ultralight']);self.assertEqual(by['L1:0']['metadata']['aircraftBasis'],'trace');self.assertEqual(by['L2:0']['metadata']['aircraftTypes'],['all'])
if __name__=='__main__':unittest.main()
