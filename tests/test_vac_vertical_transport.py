"""Invented independent cotes: no cross-row pair and no reference/category invention."""
import copy,pathlib,sys,unittest
ROOT=pathlib.Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'tools'),str(ROOT/'tools/report-vfr')]
import pdf_vac_child as C,aero_chart_local as L,vac_auto as V
SHA='a'*64

def row(alt=None,height=None,ar=None,hr=None,types=None,page=1):return {'altitudeFt':alt,'heightFt':height,'altitudeReference':ar,'heightReference':hr,'aircraftTypes':types or [],'source':{'sha256':SHA,'page':page,'box':[10,20,30,40]}}
class VerticalTransport(unittest.TestCase):
 def test_two_categories_and_two_references_remain_separate(self):
  raw={'metadata':{'aircraftTypes':['helicopter','ultralight'],'aircraftScope':'explicit','aircraftBasis':'trace','altitudes':[row(2200,None,'AMSL',types=['ultralight']),row(None,1400,hr='AGL',types=['helicopter'],page=2)]}}
  saved=copy.deepcopy(raw);m=C.meta_of(raw);self.assertEqual(raw,saved);self.assertEqual((m['altitudeFt'],m['heightFt']),(None,None));self.assertTrue(L.check_meta(m))
  self.assertEqual(m['verticalObservations'][0]['aircraftTypes'],['ultralight']);self.assertEqual(m['verticalObservations'][1]['heightReference'],'AGL');self.assertEqual(m['verticalObservations'][1]['source']['page'],2)
 def test_one_caption_owns_a_pair_but_unknown_references_stay_unknown(self):
  m=C.meta_of({'metadata':{'aircraftTypes':['helicopter'],'aircraftBasis':'trace','altitudes':[row(2200,1400)]}})
  self.assertEqual((m['altitudeFt'],m['heightFt']),(2200,1400));r=m['verticalObservations'][0];self.assertIsNone(r['heightReference']);self.assertIsNone(r['altitudeReference']);self.assertEqual(r['aircraftBasis'],'trace')
 def test_invalid_reference_and_extra_key_refuse_at_parent(self):
  m=C.meta_of({'metadata':{'altitudes':[row(2200,1400,'AMSL','AGL')]}})
  for field,value in [('altitudeReference','AGL'),('heightReference','AMSL'),('aircraftBasis','guessed'),('extra',True)]:
   bad=copy.deepcopy(m);bad['verticalObservations'][0][field]=value;self.assertFalse(L.check_meta(bad))
 def test_exact_row_budget_and_one_over(self):
  raw={'metadata':{'altitudes':[row(2200,1400)]*128}};m=C.meta_of(raw);self.assertEqual(len(m['verticalObservations']),128);self.assertTrue(L.check_meta(m));raw['metadata']['altitudes'].append(row(2200,1400))
  with self.assertRaises(ValueError):C.meta_of(raw)
 def test_changed_epoch_is_readable_without_operational_validation(self):
  self.assertIn(V.CIRCUIT_READING,L.CIRCUIT_READABLE);self.assertNotIn(V.CIRCUIT_READING,L.CIRCUIT_VALIDATED)
if __name__=='__main__':unittest.main()
