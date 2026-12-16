"""Invented Albanian compact departure scope; never a registry installation."""
import copy,json,pathlib,sys,unittest
ROOT=pathlib.Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'tools'))
import proc_compact_departure_grid as R
import proc_readers
from test_proc_compact_departure_grid import source

class AlbanianScope(unittest.TestCase):
 def test_two_runway_originals_keep_their_own_identity_positions_and_constraints(self):
  d=source();d['pages'].append(copy.deepcopy(d['pages'][0]));p=d['pages'][1];p['page']=4;p['tables'][0]['rows'][1][0]='ZEDAB 2D'
  for word in p['context']:word['text']=word['text'].replace('RWY 09','RWY 27')
  r=R.read(**d);self.assertEqual([t['runways'] for t in r['tables']],[['09'],['27']]);self.assertEqual([t['source']['page'] for t in r['tables']],[2,4]);self.assertEqual([t['legs'][0]['alt']['ft'] for t in r['tables']],[6400,6400]);self.assertEqual([t['legs'][1]['lat'] for t in r['tables']],[0,0]);self.assertTrue(all(t['status']=='doubt' for t in r['tables']))
 def test_country_candidate_is_declared_but_unregistered_and_sid_only(self):
  p=json.loads((ROOT/'docs/technique/EAIP_ALBANIA_SID_CANDIDATE.json').read_text(encoding='utf-8'));self.assertEqual(p['reader'],R.READER['name']);self.assertEqual(p['kinds'],['SID']);self.assertEqual(p['zones'],['al']);self.assertFalse(any(v['id']==p['id'] for v in proc_readers.READERS));self.assertIsNone(p['licence']['redistribution'])
 def test_same_structure_has_no_country_publisher_or_file_branch(self):
  a=source();b=copy.deepcopy(a)
  for word in b['pages'][0]['context']:word['text']=word['text'].replace('ZZZZ','YYYY').replace('INVENTED PUBLISHER','ANOTHER SERVICE')
  b['reference']['gen']=b['reference']['gen'].replace(b'INVENTED PUBLISHER',b'ANOTHER SERVICE')
  r=R.read(**b);self.assertEqual(r['tables'][0]['icao'],'YYYY');self.assertEqual(r['tables'][0]['legs'],R.read(**a)['tables'][0]['legs'])

if __name__=='__main__':unittest.main()
