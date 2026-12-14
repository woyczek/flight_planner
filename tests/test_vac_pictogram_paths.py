"""Invented airplane/rotor directions on distinct inks, without joined geometry."""
import copy,json,pathlib,sys,unittest
from unittest.mock import patch
sys.path[:0]=[str(pathlib.Path(__file__).resolve().parents[1]/'tools/report-vfr'),str(pathlib.Path(__file__).parent)]
import vac_aircraft_glyphs as G,vac_pictogram_paths as P,vac_trace_geometry as T,vac_runway_axes as A
from test_vac_aircraft_glyphs import plane,rotor,SHA

def stroke(ref,pts,ink):return {'ref':ref,'path':[['m',pts[0]]]+[['l',p] for p in pts[1:]],'stroke':True,'fill':False,'linewidth':1.4,'stroking_color':[0,0,0] if ink=='black' else [0,1,0]}
def source():
 objects=plane()+rotor()+[stroke('L0',[[80,100],[98,100]],'black'),stroke('L1',[[122,100],[150,100],[150,50]],'black'),stroke('L2',[[240,100],[222,100]],'green'),stroke('L3',[[192,100],[150,100],[150,50]],'green')];records=[{'text':s,'x':150,'y':y} for s,y in [('360°',56),('180°',5),('36',54),('18',7)]];bounds=[0,0,500,400];strip={'ref':'L99','path':[['m',[150,48]],['l',[150,10]]],'stroke':True,'fill':False,'linewidth':3,'stroking_color':[0,0,0]};g=G.read(objects,sha256=SHA,page=2,bounds=bounds);axes=A.read([strip],records,bounds=bounds,sha256=SHA,page=2);tracks={ink:T.read(objects,records,'VISUAL LANDING',sha256=SHA,page=2,size=[500,600],kind='VAC',bounds=bounds,ink=ink) for ink in ('black','green')};return g,tracks,axes

class PictogramPaths(unittest.TestCase):
 def test_plane_left_and_rotor_right_stay_separate_on_the_same_runway(self):
  data=source();saved=copy.deepcopy(data);r=P.read(*data);self.assertEqual(data,saved);self.assertEqual({(v['runway'],v['aircraftKind'],v['hand']) for v in r['observations']},{('36','fixed-wing','MG'),('36','rotorcraft','MD')})
  for v in r['observations']:self.assertEqual(v['handMethod'],'published_aircraft_pictogram');self.assertFalse(v['occlusion']['geometryAdded']);self.assertEqual(len(v['paths']),2);self.assertIn('complete-geometry-unread',v['unread']);self.assertTrue(v['requiresReview'])
  self.assertEqual(r['verdict'],'doute')
 def test_wrong_ink_or_missing_path_does_not_borrow_the_other_aircraft_path(self):
  g,t,a=source();t['green']['fragments']=[];r=P.read(g,t,a);self.assertEqual([x['aircraftKind'] for x in r['observations']],['fixed-wing']);self.assertEqual(r['unresolved'][0]['aircraftKind'],'rotorcraft')
 def test_duplicate_supported_path_is_ambiguous_not_nearest_choice(self):
  g,t,a=source();f=copy.deepcopy(t['black']['fragments'][0]);f['id']='L88:0';t['black']['fragments'].append(f);r=P.read(g,t,a);self.assertNotIn('fixed-wing',[v['aircraftKind'] for v in r['observations']]);self.assertIn('ambiguous-pictogram-paths',[v['reason'] for v in r['unresolved']])
 def test_foreign_page_or_original_cannot_join(self):
  for kind in ('axes','tracks'):
   g,t,a=source()
   if kind=='axes':a['page']=3
   else:t['green']['sha256']='b'*64
   with self.assertRaises(ValueError):P.read(g,t,a)
 def test_path_gap_outside_pictogram_does_not_become_a_connection(self):
  g,t,a=source();f=t['black']['fragments'][1];f['pdfXY'][0]=[140,100];f['commands'][0][1]=[140,100];r=P.read(g,t,a);self.assertNotIn('fixed-wing',[v['aircraftKind'] for v in r['observations']])
 def test_runway_direction_and_position_must_be_unique(self):
  g,t,a=source();a['axes'].append(copy.deepcopy(a['axes'][0]));r=P.read(g,t,a);self.assertFalse(r['observations']);self.assertTrue(all(v['reason']=='ambiguous-pictogram-runway' for v in r['unresolved']))
 def test_source_paint_reversal_does_not_choose_the_hand(self):
  g,t,a=source();before=P.read(g,t,a)
  for report in t.values():
   for f in report['fragments']:
    f['pdfXY'].reverse();f['commands']=[['m',f['pdfXY'][0]]]+[['l',p] for p in f['pdfXY'][1:]]
  after=P.read(g,t,a);self.assertEqual([(v['runway'],v['aircraftKind'],v['hand']) for v in before['observations']],[(v['runway'],v['aircraftKind'],v['hand']) for v in after['observations']]);self.assertTrue(all(p['reverse'] for v in after['observations'] for p in v['paths']))
 def test_exact_comparison_output_and_observation_limits_then_one_beyond(self):
  data=source();r=P.read(*data);checks=r['stats']['checks'];chars=len(json.dumps(r,ensure_ascii=False,allow_nan=False,separators=(',',':')))
  with patch.object(P,'MAX_CHECKS',checks),patch.object(P,'MAX_OUTPUT',chars),patch.object(P,'MAX_OBSERVATIONS',2):self.assertEqual(P.read(*data),r)
  for key,value in [('MAX_CHECKS',checks-1),('MAX_OUTPUT',chars-1),('MAX_OBSERVATIONS',1)]:
   with patch.object(P,key,value),self.assertRaises(ValueError):P.read(*data)
 def test_exact_sample_command_and_fragment_limits_then_one_less(self):
  data=source();r=P.read(*data)
  for key,count in [('MAX_SAMPLES',r['stats']['samples']),('MAX_COMMANDS',r['stats']['commands']),('MAX_FRAGMENTS',r['stats']['fragments'])]:
   with patch.object(P,key,count):self.assertEqual(P.read(*data),r)
   with patch.object(P,key,count-1),self.assertRaises(ValueError):P.read(*data)
 def test_full_32_observation_bound_and_next_symbol(self):
  objects=[]
  for i in range(32):
   dy=i*50;body=copy.deepcopy(plane());paths=[stroke('L0',[[80,100+dy],[98,100+dy]],'black'),stroke('L1',[[122,100+dy],[150,100+dy],[150,50]],'black')]
   for j,o in enumerate(body):
    o['ref']='C'+str(i*10+j)
    for c in o['path']:
     for p in c[1:]:p[1]+=dy
   for j,o in enumerate(paths):o['ref']='L'+str(i*2+j)
   objects.extend(body+paths)
  bounds=[0,0,500,2000];g=G.read(objects,sha256=SHA,page=2,bounds=bounds);axes=source()[2];tracks={'black':T.read(objects,[],'VISUAL LANDING',sha256=SHA,page=2,size=[500,2000],kind='VAC',bounds=bounds)}
  self.assertEqual(len(P.read(g,tracks,axes)['observations']),32)
  g['symbols'].append(dict(g['symbols'][0],id='extra'))
  with self.assertRaises(ValueError):P.read(g,tracks,axes)
 def test_malformed_axis_values_refuse_without_a_guess(self):
  for change in [{'widthPt':float('nan')},{'runways':['99']},{'diagramPdfXY':[[1,2]]}]:
   g,t,a=source();a['axes'][0].update(change)
   with self.assertRaises(ValueError):P.read(g,t,a)

 def test_no_file_or_base_feedback(self):
  import builtins
  data=source()
  with patch.object(builtins,'open',side_effect=AssertionError('unexpected IO')):self.assertEqual(P.read(*data),P.read(*data))
 def test_green_source_selection_is_closed_and_does_not_recolor_black_paths(self):
  g,t,a=source();self.assertEqual({f['objectRef'] for f in t['black']['fragments']},{'L0','L1'});self.assertEqual({f['objectRef'] for f in t['green']['fragments']},{'L2','L3'})
  with self.assertRaises(ValueError):T.read([],[],'VISUAL LANDING',sha256=SHA,page=2,size=[500,600],kind='VAC',ink='invented')

if __name__=='__main__':unittest.main()
