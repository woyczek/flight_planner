"""Invented source stroke/hand associations without a preference policy."""
import json,pathlib,sys,tempfile,unittest
from unittest.mock import patch
sys.path[:0]=[str(pathlib.Path(__file__).resolve().parents[1]/'tools/report-vfr'),str(pathlib.Path(__file__).parent)]
import vac_stroke_hand_evidence as S,vac_auto as A
from test_vac_published_turns import trace,patterned,pdf
class StrokeHandEvidence(unittest.TestCase):
 def test_source_turn_styles_do_not_become_a_preferred_hand(self):
  r=S.read(trace(patterned()),icao='ZZZZ',kind='VAC');self.assertEqual({(v['hand'],v['turnStyle']) for v in r['rows']},{('MD','solid'),('MG','dashed')});self.assertTrue(all(v['meaning']=='unqualified' for v in r['rows']));self.assertIn('preference-unread',r['unread']);self.assertTrue(all('preferred' not in v for v in r['rows']))
 def test_unknown_runway_is_not_a_style_hand_default(self):
  t=trace(patterned());t['arrows'][0]['runways']=[];self.assertEqual(S.read(t,icao='ZZZZ',kind='VAC')['rows'],[])
 def test_exact_work_and_output_bounds_then_one_less(self):
  t=trace(patterned());r=S.read(t,icao='ZZZZ',kind='VAC');n=len(json.dumps(r,ensure_ascii=False,allow_nan=False,separators=(',',':')))
  with patch.object(S,'MAX_CHECKS',r['stats']['checks']),patch.object(S,'MAX_OUTPUT',n):self.assertEqual(S.read(t,icao='ZZZZ',kind='VAC'),r)
  for key,val in [('MAX_CHECKS',r['stats']['checks']-1),('MAX_OUTPUT',n-1)]:
   with patch.object(S,key,val),self.assertRaises(ValueError):S.read(t,icao='ZZZZ',kind='VAC')
 def test_no_io_and_complete_pdf_channel(self):
  import builtins
  t=trace(patterned())
  with patch.object(builtins,'open',side_effect=AssertionError('unexpected IO')):self.assertEqual(S.read(t,icao='ZZZZ',kind='VAC'),S.read(t,icao='ZZZZ',kind='VAC'))
  with tempfile.TemporaryDirectory() as name:
   p=pathlib.Path(name)/'invented.pdf';p.write_bytes(pdf(patterned()));entry={'icao':'ZZZZ','sources':{'VAC':{'file':str(p)}}};out=A.extract_automatic(entry);self.assertEqual(out['vac']['strokeHandCandidates'],A.automatic_seed(entry)['vac']['strokeHandCandidates']);self.assertEqual(len(out['vac']['strokeHandCandidates']['VAC'][0]['rows']),2)
if __name__=='__main__':unittest.main()
