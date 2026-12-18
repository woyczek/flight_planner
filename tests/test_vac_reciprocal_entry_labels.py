"""Invented displaced reciprocal labels for metadata-only final entry signs."""
import copy,io,json,pathlib,sys,unittest
from unittest.mock import patch
sys.path[:0]=[str(pathlib.Path(__file__).resolve().parents[1]/'tools/report-vfr'),str(pathlib.Path(__file__).parent)]
import vac_trace_geometry as T,vac_published_turns as P,vac_drawn_tracks as M
from test_vac_auto_circuits import fixture
from test_vac_drawn_tracks import inputs
SHA='a'*64

def sample(distance=45):
 v=fixture();v['labels']=[{'text':'13','x':110+distance,'y':100},{'text':'31','x':250,'y':100}]
 return v

def read(v):return T.read(v['objects'],v['labels'],v['text'],sha256=SHA,page=2,size=v['size'],kind='VAC',styles='published',bounds=[0,0,*v['size']])

class ReciprocalEntries(unittest.TestCase):
 def test_exact_45_point_source_limit_and_next_value(self):
  t=read(sample());self.assertEqual(t['arrows'][0]['runways'],['13']);r=P.read(t,icao='ZZZZ',kind='VAC');self.assertEqual({(x['runway'],x['hand']) for x in r['rows']},{('13','MG'),('13','MD')})
  t=read(sample(45.001));self.assertEqual(t['arrows'][0]['runways'],[]);self.assertEqual(P.read(t,icao='ZZZZ',kind='VAC')['rows'],[])
 def test_missing_or_damaged_reciprocal_is_not_guessed(self):
  for name in ('32','31R','3?'):
   v=sample();v['labels'][1]['text']=name;self.assertEqual(P.read(read(v),icao='ZZZZ',kind='VAC')['rows'],[])
  v=sample();v['labels'].pop();self.assertEqual(P.read(read(v),icao='ZZZZ',kind='VAC')['rows'],[])
 def test_duplicate_source_or_opposed_axis_remains_unresolved(self):
  v=sample();v['labels'].append(copy.deepcopy(v['labels'][0]));self.assertEqual(P.read(read(v),icao='ZZZZ',kind='VAC')['rows'],[])
  v=sample();v['labels'][1]['x']=40;self.assertEqual(P.read(read(v),icao='ZZZZ',kind='VAC')['rows'],[])
 def test_no_outside_map_identity_is_imported(self):
  v=sample();v['labels'][1]['x']=500;self.assertEqual(P.read(read(v),icao='ZZZZ',kind='VAC')['rows'],[])
 def test_both_hands_are_entry_metadata_without_track_geometry(self):
  v=sample();base=copy.deepcopy(v['objects'][1]);v['objects']=v['objects'][:1]+[{**base,'ref':'C1','path':[['m',[50,80]],['c',[50,90],[50,100],[60,100]],['l',[110,100]]]},{**base,'ref':'C2','path':[['m',[50,120]],['c',[50,110],[50,100],[60,100]],['l',[110,100]]]}];t=read(v);d=inputs(v['objects']);d['sha256']=SHA;d['words']['sha256']=SHA
  for ink,report in d['tracks'].items():report['sha256']=SHA
  d['tracks']['black']=t;d['turns']=P.read(t,icao='ZZZZ',kind='VAC')['rows'];r=M.read(**d)
  self.assertEqual(r['traces'],[]);self.assertEqual({(tuple(e['runways']),e['hand']) for e in r['entryIndications']},{(('13',),'MG'),(('13',),'MD')});self.assertTrue(all(not e['drawable'] for e in r['entryIndications']))
 def test_replay_is_pure_and_preserves_input(self):
  v=sample();saved=copy.deepcopy(v);expected=read(v)
  with patch('builtins.open',side_effect=AssertionError('IO')),patch('io.open',side_effect=AssertionError('IO')):self.assertEqual(read(v),expected)
  self.assertEqual(v,saved);self.assertEqual(read(v),read(v))

if __name__=='__main__':unittest.main()
