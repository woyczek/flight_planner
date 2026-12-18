"""Invented edge cases for entry signs: bounds, categories and repeated captures."""
import copy,json,pathlib,sys,unittest
from unittest.mock import patch
sys.path[:0]=[str(pathlib.Path(__file__).resolve().parents[1]/'tools/report-vfr'),str(pathlib.Path(__file__).parent)]
import vac_drawn_tracks as M
from test_vac_drawn_tracks import inputs,stroke,dart,word
from test_vac_entry_runway_binding import case,row

def repeated(names):
 d=case();a=d['tracks']['black']['arrows'][0];a['runways']=['08L']
 other=copy.deepcopy(d['tracks']['black']);other['arrows'][0]['runways']=names
 d['additional']=[{'ink':'black','family':'short-dash','report':other}]
 return d

def many():
 objects=[]
 for i in range(64):
  x=10+(i%8)*60;y=10+(i//8)*55
  objects.extend([stroke('C'+str(i*3),[['m',[x,y]],['c',[x,y+10],[x+10,y+20],[x+20,y+20]],['l',[x+30,y+20]]]),stroke('C'+str(i*3+1),[['m',[x,y+40]],['c',[x,y+30],[x+10,y+20],[x+20,y+20]],['l',[x+30,y+20]]]),dart('C'+str(i*3+2),[x+30,y+20],[1,0])])
 return objects

def many_inputs(over=False):
 objects=many();d=inputs([])
 for i in range(64):
  group=objects[i*3:i*3+3]
  if over and i==0:group=group+[stroke('C999',[['m',[10,15]],['c',[10,25],[20,30],[30,30]],['l',[40,30]]])]
  report=inputs(group)['tracks']['black']
  for key in ('fragments','arrows'):d['tracks']['black'][key].extend(report[key])
 return d

class EntryEdges(unittest.TestCase):
 def test_repeated_arrow_cannot_silently_change_its_runway(self):
  for names in (['08R'],[],['08L','08R']):
   d=repeated(names)
   with self.assertRaises(ValueError):M.read(**d)
 def test_consistent_repeated_arrow_deduplicates_without_new_entry(self):
  d=repeated(['08L']);a=M.read(**d);self.assertEqual(a['entryIndications'][0]['runways'],['08L']);self.assertEqual(len(a['entryIndications']),1)
 def test_duplicate_runway_names_refuse_before_output(self):
  d=case();d['tracks']['black']['arrows'][0]['runways']=['08L','08L']
  with self.assertRaises(ValueError):M.read(**d)
 def test_250_point_entry_limit_and_next_value(self):
  def value(x):return inputs([stroke('C0',[['m',[x,100]],['l',[200,100]],['l',[200,200]]]),dart('C1',[200,195],[0,1])])
  a=M.read(**value(50));self.assertEqual(len(a['entryIndications']),1);self.assertEqual(a['traces'],[])
  b=M.read(**value(49.999));self.assertEqual(b['entryIndications'],[]);self.assertTrue(b['traces']);self.assertEqual(b['traces'][0]['geometryCompleteness'],'partial')
 def test_exact_128_entry_limit_and_next_entry(self):
  a=M.read(**many_inputs());self.assertEqual(len(a['entryIndications']),128);self.assertEqual(a['traces'],[])
  with self.assertRaises(ValueError):M.read(**many_inputs(over=True))
 def test_page_2000_is_source_identity_not_a_printed_label(self):
  d=case();d['page']=2000;d['words']['page']=2000
  for r in d['tracks'].values():r['page']=2000
  self.assertEqual(M.read(**d)['entryIndications'][0]['source']['page'],2000)
  d['page']=2001
  with self.assertRaises(ValueError):M.read(**d)
 def test_same_runway_can_have_distinct_category_hands_without_transfer(self):
  d=case(words=[word('ULM',[100,96,125,104])]);d['turns']=[row('08L')];e=M.read(**d)['entryIndications'][0]
  self.assertEqual((e['hand'],e['runways'],e['metadata']['aircraftTypes']),('MD',['08L'],['ultralight']))
  d['turns']=[row('08R',hand='MG')];e=M.read(**d)['entryIndications'][0];self.assertEqual(e['runways'],[]);self.assertEqual(e['metadata']['aircraftTypes'],['ultralight'])
 def test_one_arrow_never_assigns_two_parallel_runways(self):
  d=case();d['tracks']['black']['arrows'][0]['runways']=['08L','08R']
  with self.assertRaises(ValueError):M.read(**d)
 def test_green_category_conflict_stays_explicit(self):
  objects=[{**stroke('C0',[['m',[100,100]],['c',[155,100],[200,145],[200,200]]]),'stroking_color':[0,.8,0]},{**dart('C1',[200,190],[0,1]),'non_stroking_color':[0,.8,0]}]
  d=inputs(objects,[word('ULM',[100,96,125,104])]);e=M.read(**d)['entryIndications'][0]
  self.assertEqual(e['metadata']['aircraftTypes'],['helicopter']);self.assertIn('aircraft-category-conflict',e['metadata']['unread']);self.assertEqual(e['runways'],[])
 def test_thin_ulm_track_is_not_relabelled_as_a_qualified_entry(self):
  import vac_trace_geometry as T
  objects=[{**stroke('C0',[['m',[100,100]],['c',[155,100],[200,145],[200,200]]]),'linewidth':.56,'dash':([4,2],0)},dart('C1',[200,190],[0,1])]
  d=inputs(objects,[word('ULM',[100,96,125,104])]);report=T.read(objects,[],d['text'],sha256=d['sha256'],page=2,size=[500,500],kind='VAC',styles='published',stroke_family='thin-dash');d['additional']=[{'ink':'black','family':'thin-dash','report':report}]
  r=M.read(**d);self.assertEqual(r['entryIndications'],[]);self.assertEqual(len(r['traces']),1);self.assertEqual(r['traces'][0]['metadata']['aircraftTypes'],['ultralight']);self.assertEqual(r['traces'][0]['metadata']['runways'],[])
 def test_pure_repeat_with_repeated_capture(self):
  d=repeated(['08L']);saved=copy.deepcopy(d);a=M.read(**d)
  with patch('builtins.open',side_effect=AssertionError('IO')),patch('io.open',side_effect=AssertionError('IO')):self.assertEqual(M.read(**d),a)
  self.assertEqual(d,saved);self.assertEqual(json.dumps(M.read(**d),sort_keys=True),json.dumps(a,sort_keys=True))

if __name__=='__main__':unittest.main()
