"""Invented source pairs: doubtful order is kept, without a base-ground repair."""
import copy,json,pathlib,sys,unittest
from unittest.mock import patch
sys.path[:0]=[str(pathlib.Path(__file__).resolve().parents[1]/'tools'),str(pathlib.Path(__file__).resolve().parents[1]/'tools/report-vfr'),str(pathlib.Path(__file__).parent)]
import vac_track_metadata as T,vac_drawn_tracks as M
from test_vac_drawn_tracks import inputs,line,word,SHA
class HeightPairs(unittest.TestCase):
 def read(self,text):return M.read(**inputs([line('L0',[20,100],[180,100])],[word(text,[70,91,125,99])],kind='VACH'))
 def test_valid_equal_and_reversed_pairs_are_not_silently_exchanged(self):
  for raw,expected in [('1600 (1100)',(1600,1100)),('1000 (1000)',(1000,1000)),('80 (7600)',(None,None))]:
   t=self.read(raw)['traces'][0];obs=t['metadata']['altitudes'][0];self.assertEqual((obs['altitudeFt'],obs['heightFt']),expected);self.assertEqual(obs['text'],raw);self.assertEqual((obs['source']['sha256'],obs['source']['page']),(SHA,2))
   if expected==(None,None):self.assertIn('altitude-height-order-unqualified',obs['unread']);self.assertIn('altitude-height-order-unqualified',t['metadata']['unread'])
 def test_two_positioned_words_retain_the_doubt(self):
  r=M.read(**inputs([line('L0',[20,100],[180,100])],[word('80',[70,91,88,99]),word('(7600)',[90,91,120,99])],kind='VACH'));obs=r['traces'][0]['metadata']['altitudes'];self.assertTrue(obs);self.assertTrue(all(o['altitudeFt']is None and o['heightFt']is None for o in obs));self.assertTrue(any('altitude-height-order-unqualified' in o['unread'] for o in obs))
 def test_own_units_and_bounds_hold_at_the_limit(self):
  self.assertEqual(T.pair_values(100000,50000,True),(100000,50000,[]));self.assertEqual(T.pair_values(1600,1100,False),(None,None,['altitude-unit-unread']))
  for args in [(100001,50000,True),(100000,50001,True),(True,1,True),(1000,0,True)]:self.assertEqual(T.pair_values(*args),(None,None,['altitude-value-unread']))
 def test_independent_explicit_cotes_do_not_form_a_false_compact_pair(self):
  import pdf_vac_child as C
  f={'metadata':{'altitudes':[{'altitudeFt':80,'heightFt':None},{'altitudeFt':None,'heightFt':7600}]}};m=C.meta_of(f);self.assertEqual((m['altitudeFt'],m['heightFt']),(None,None));self.assertEqual(f['metadata']['altitudes'][0]['altitudeFt'],80)
  f['metadata']['altitudes'][0]['altitudeFt']=8600;m=C.meta_of(f);self.assertEqual((m['altitudeFt'],m['heightFt']),(8600,7600))
  f['metadata']['altitudes']=[{'altitudeFt':8600,'heightFt':7600}];m=C.meta_of(f);self.assertEqual((m['altitudeFt'],m['heightFt']),(8600,7600))
 def test_separate_printed_altitude_and_height_keep_their_own_evidence_and_doubt(self):
  r=M.read(**inputs([line('L0',[20,100],[180,100])],[word('ALT 80 FT',[40,91,75,99]),word('HGT 7600 FT',[120,91,165,99])],kind='VACH'));m=r['traces'][0]['metadata'];self.assertIn('altitude-height-order-unqualified',m['unread']);self.assertTrue(any(o['altitudeFt']==80 for o in m['altitudes']));self.assertTrue(any(o['heightFt']==7600 for o in m['altitudes']))
 def test_repeat_input_and_unchanged_geometry(self):
  d=inputs([line('L0',[20,100],[180,100])],[word('80 (7600)',[70,91,125,99])],kind='VACH');saved=copy.deepcopy(d);a=M.read(**d)
  import builtins,io
  with patch.object(builtins,'open',side_effect=AssertionError('IO')),patch.object(io,'open',side_effect=AssertionError('IO')):self.assertEqual(M.read(**d),a)
  d['words']['words'][0]['text']='1600 (1100)';b=M.read(**d);self.assertEqual(a['traces'][0]['pointsPdf'],b['traces'][0]['pointsPdf']);self.assertEqual(saved['words']['words'][0]['text'],'80 (7600)')
if __name__=='__main__':unittest.main()
