"""Invented native triangle interruption, with source-only bounded proofs."""
import pathlib,sys,unittest
ROOT=pathlib.Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'tools/report-vfr'),str(ROOT/'tests')]
from test_vac_drawn_tracks import inputs,line
from test_vac_complex_traces import stroke
import vac_drawn_tracks as D

def drawing(ink='green'):
 objects=[line('L0',[20,100],[80,100],ink),line('L1',[90,100],[160,100],ink)]
 triangle=stroke('C2',[['m',[81,96]],['l',[89,100]],['l',[81,104]],['h']]);triangle.update(fill=True,stroke=False,non_stroking_color=[0,.8,0]);return objects,triangle
class Triangle(unittest.TestCase):
 def test_actual_triangle_footprint_joins_without_deducing_a_hand(self):
  objects,tri=drawing();r=D.read(**inputs(objects),native=objects+[tri]);self.assertEqual(len(r['traces']),1);t=r['traces'][0];self.assertEqual(t['metadata']['hands'],[]);self.assertEqual(t['metadata']['aircraftTypes'],['helicopter']);self.assertEqual(t['reconstructions'][0]['kind'],'source-triangle-mask');self.assertEqual(t['reconstructions'][0]['mask']['source']['sha256'],'a'*64)
 def test_no_triangle_or_other_ink_does_not_close_a_hole(self):
  objects,tri=drawing();self.assertEqual(len(D.read(**inputs(objects),native=objects)['traces']),2)
  objects,tri=drawing('black');self.assertEqual(len(D.read(**inputs(objects),native=objects+[tri])['traces']),2)
 def test_glyph_painted_stroke_is_part_of_its_source_mask(self):
  objects,_=drawing();d=inputs(objects)
  for width,count in [(0,2),(.2,1)]:
   d['glyphs']=[{'sha256':'a'*64,'page':2,'symbols':[{'id':'C99','aircraftKind':'rotorcraft','tailPdf':[90,100],'nosePdf':[80,100],'footprintPdf':[81,96,87.95,104],'sourceShapes':[{'linewidth':width}]}]}]
   r=D.read(**d);self.assertEqual(len(r['traces']),count)
 def test_curved_stubs_align_with_opposite_glyph_terminals(self):
  objects=[line('L0',[20,120],[80,100],'green'),line('L1',[90,100],[160,120],'green')];d=inputs(objects)
  d['glyphs']=[{'sha256':'a'*64,'page':2,'symbols':[{'id':'C99','aircraftKind':'rotorcraft','tailPdf':[81,100],'nosePdf':[89,100],'footprintPdf':[79,96,91,104]}]}]
  self.assertEqual(len(D.read(**d)['traces']),1)
  d['glyphs'][0]['symbols'][0]['nosePdf']=[89,104]
  self.assertEqual(len(D.read(**d)['traces']),2)
 def test_no_nearest_branch_choice(self):
  objects,tri=drawing();objects.append(line('L2',[90,101],[160,101],'green'));r=D.read(**inputs(objects),native=objects+[tri]);self.assertEqual(len(r['traces']),3)
if __name__=='__main__':unittest.main()
