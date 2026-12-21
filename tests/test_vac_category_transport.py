"""All invented source categories survive compact retention without relabelling."""
import pathlib,sys,unittest
ROOT=pathlib.Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'tools')]
import pdf_vac_child as C
import aero_chart_local as L
class Categories(unittest.TestCase):
 def test_all_source_categories_survive_child_and_saved_file(self):
  for typ in ('all','glider','helicopter','jet','powered-aircraft','towing','turboprop','ultralight'):
   raw={'metadata':{'aircraftTypes':[typ],'aircraftScope':'explicit','aircraftBasis':'trace'}}
   m=C.meta_of(raw);self.assertEqual(m['aircraftTypes'],[typ]);self.assertTrue(L.check_meta(m))
 def test_unknown_category_is_not_a_supported_category(self):
  m=C.meta_of({'metadata':{'aircraftTypes':['ultralight'],'aircraftScope':'explicit'}});m['aircraftTypes']=['anything']
  self.assertFalse(L.check_meta(m))
if __name__=='__main__':unittest.main()
