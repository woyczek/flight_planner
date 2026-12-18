"""Invented printed reference pairs; no real source coordinates."""
import pathlib,sys,unittest
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'tools/report-vfr'))
import vac_reference_pair as R
import vac_auto as A

class ReferencePairs(unittest.TestCase):
 def test_split_labels_and_four_hemispheres(self):
  for n,s in [('N',1),('S',-1)]:
   for e,t in [('E',1),('W',-1)]:
    p=R.read('LA T : 52 24 30 '+n+'\nL O N G : 012 18 00 '+e);self.assertEqual(p,[12.3*t,(52+24/60+30/3600)*s])
 def test_legacy_contiguous_and_spaced_same_position(self):
  a=R.read('LAT: 52 24 30 N LONG: 012 18 00 E');self.assertEqual(a,A.arp_position('LA T: 52 24 30 N\nLONG: 012 18 00 E'))
 def test_no_coordinate_borrowing_across_prose(self):
  for gap in [' A different paragraph ', '\nALT AD : 123\n', ' '*17]:self.assertIsNone(R.read('LAT: 52 24 30 N'+gap+'LONG: 012 18 00 E'))
 def test_invalid_minutes_seconds_degrees_and_axes_stay_unknown(self):
  for a,b in [('52 60 00 N','012 18 00 E'),('52 24 60 N','012 18 00 E'),('91 00 00 N','012 18 00 E'),('52 24 30 N','181 00 00 E'),('52 24 30 E','012 18 00 N'),('90 00 01 N','180 00 00 E')]:self.assertIsNone(R.read('LAT: '+a+'\nLONG: '+b))
 def test_boundary_degrees_and_fractional_second(self):
  self.assertEqual(R.read('LAT: 90 00 00 N LONG: 180 00 00 W'),[-180,90]);self.assertEqual(R.read('LAT: 00 00 00,5 S LONG: 000 00 00.5 E'),[.5/3600,-.5/3600])
 def test_text_bound_exact_then_one_more(self):
  t='LAT: 52 24 30 N LONG: 012 18 00 E';self.assertIsNotNone(R.read(t+' '*(R.MAX_TEXT-len(t))))
  with self.assertRaises(ValueError):R.read(t+' '*(R.MAX_TEXT-len(t)+1))
 def test_repeat_without_any_disk_or_clock_dependency(self):
  from unittest.mock import patch
  t='LAT: 52 24 30 N LONG: 012 18 00 E';a=R.read(t)
  with patch('builtins.open',side_effect=AssertionError('unexpected IO')):self.assertEqual(R.read(t),a)
 def test_position_evidence_points_to_the_printed_pair(self):
  t='Invented header\nLA T: 52 24 30 N\nLONG: 012 18 00 E\nOther prose';e=R.evidence(t,sha256='a'*64,page=2);self.assertEqual(t[e['textSpan'][0]:e['textSpan'][1]],e['sourceText']);self.assertEqual(e['position'],R.read(t));self.assertEqual(e['page'],2)
 def test_full_original_API_keeps_reference_pair_and_source_identity(self):
  import tempfile
  from test_vac_auto_circuits import fixture,invented_pdf
  v=fixture();v['extraLines']=['LA T : 52 24 30 N','LONG : 012 18 00 E']
  with tempfile.TemporaryDirectory() as name:
   p=pathlib.Path(name)/'invented.pdf';p.write_bytes(invented_pdf(v));a=A.extract_automatic({'icao':'ZZZZ','sources':{'VAC':{'file':str(p)}}});e=a['vac']['referencePairEvidence']['VAC'];self.assertEqual(e['sha256'],A.circuit_source_sha(p));self.assertEqual(e['page'],1);self.assertEqual(a['vac']['referencePoints']['VAC'],[12.3,52+24/60+30/3600])
 def test_reference_evidence_physical_page_bound(self):
  t='LAT: 52 24 30 N LONG: 012 18 00 E';self.assertIsNotNone(R.evidence(t,sha256='a'*64,page=2000))
  for p in (0,2001,True):
   with self.assertRaises(ValueError):R.evidence(t,sha256='a'*64,page=p)

if __name__=='__main__':unittest.main()
