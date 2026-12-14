"""Lithuanian-layout invented cases remain distinct from the generic family tests."""
import copy,json,pathlib,sys,unittest
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'tools'))
import proc_serial_coding_grid as R
FIXTURE=pathlib.Path(__file__).parent/'fixtures/procedure_authors/serial_coding_grid/lt-invented.json'
def source():return json.loads(FIXTURE.read_text(encoding='utf-8'))

class LithuanianLayout(unittest.TestCase):
 def test_repeated_route_titles_and_side_by_side_coordinates_keep_source_scope(self):
  d=source();r=R.read(**d);self.assertEqual([len(t['legs']) for t in r['tables']],[2,3]);self.assertEqual([t['name'] for t in r['tables']],['ZALFA 2D','ZBRAV 3E']);self.assertEqual(len(r['source']['coordinateRows']),4);self.assertTrue(all(p['lat'] is None and p['lon'] is None for t in r['tables'] for p in t['legs']));self.assertTrue(all('coordinate-datum' in t['partial']['unread'] for t in r['tables']))
 def test_a_printed_empty_flyover_cell_never_shifts_course_or_implies_false(self):
  p=R.read(**source())['tables'][1]['legs'][-1];self.assertIsNone(p['over']);self.assertEqual((p['crs'],p['true'],p['nm']),(85,90,6.004));self.assertEqual(p['sourceCells'][3]['text'],'')
 def test_a_bad_branch_refuses_only_its_named_route_and_keeps_the_other(self):
  d=source();d['pages'][0]['tables'][1]['rows'][-1][1]='RF';r=R.read(**d);self.assertEqual([t['name'] for t in r['tables']],['ZALFA 2D']);self.assertEqual(r['refused'],['ZBRAV 3E']);self.assertEqual(r['source']['reader'],R.READER)
 def test_unused_coordinate_observations_are_retained_without_a_procedure(self):
  r=R.read(**source());self.assertIn('ZENXX',[p['id'] for p in r['source']['coordinateRows']]);self.assertNotIn('ZENXX',[p['id'] for t in r['tables'] for p in t['legs']]);self.assertEqual(r['source']['coordinateRows'][-1]['source'][0]['page'],3)

if __name__=='__main__':unittest.main()
