"""One invented physical Common coding family reused for SID and STAR.
The existing invented German-layout fixture supplies only structure and invented
positions. Arrival titles below are fabricated variants, not a second publisher.
"""
import copy,json,pathlib,sys,unittest
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'tools'))
import proc_common_coding_grid as R,proc_geometry as G
P=pathlib.Path(__file__).parent/'fixtures/procedure_authors/common_coding_grid/coding.json'

def page(kind):
 d=json.loads(P.read_text(encoding='utf-8'))
 if kind=='STAR':d['rows']=[r.replace('DEPARTURE','ARRIVAL').replace('(SID)','(STAR)') for r in d['rows']]
 return d

class FamilyReuse(unittest.TestCase):
 def test_same_reader_reads_both_kinds_and_preserves_every_position(self):
  results=[]
  for kind in ('SID','STAR'):
   d=page(kind);saved=copy.deepcopy(d);r=R.read(**d);self.assertEqual(d,saved);self.assertEqual(r['kind'],kind);self.assertEqual(r['tables'][0]['kind'],kind);self.assertTrue(all(p['lat'] is not None and p['lon'] is not None for p in r['tables'][0]['legs']));self.assertEqual(G.check_legs(r['tables'][0]['legs'])['gaps'],[]);results.append(r['tables'][0]['legs'])
  self.assertEqual(*results)
 def test_missing_datum_does_not_gain_positions_when_reused_as_star(self):
  for kind in ('SID','STAR'):
   d=page(kind);d['rows'].remove('Datum WGS84');r=R.read(**d);self.assertTrue(all(p['lat'] is None and p['lon'] is None for p in r['tables'][0]['legs']));self.assertIn('positions',r['tables'][0]['partial']['unread'])
 def test_reuse_keeps_unknown_constraints_and_rejected_terminators(self):
  for kind in ('SID','STAR'):
   d=page(kind);d['native']['tables'][0]['rows'][1][8]='unread constraint';r=R.read(**d);self.assertIsNone(r['tables'][0]['legs'][0]['alt']);self.assertTrue(r['warnings']);self.assertIn('cells',r['tables'][0]['partial']['unread'])
   d=page(kind);d['native']['tables'][0]['rows'][1][1]='XX';r=R.read(**d);self.assertFalse(r['tables']);self.assertEqual(r['refused'],['ZENDD 2K'])
 def test_an_approach_is_not_promoted_to_the_common_sid_star_family(self):
  d=page('SID');d['rows']=[r.replace('ROUTES (SID)','INSTRUMENT APPROACH') for r in d['rows']];self.assertFalse(R.detect(d['rows']));self.assertFalse(R.read(**d)['tables'])

if __name__=='__main__':unittest.main()
