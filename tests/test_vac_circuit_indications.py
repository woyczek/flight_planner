"""Invented source figures: hand facts, source provenance and unqualified loops."""
import copy,json,pathlib,sys,unittest
from unittest.mock import patch
sys.path[:0]=[str(pathlib.Path(__file__).resolve().parents[1]/'tools/report-vfr'),str(pathlib.Path(__file__).parent)]
import vac_trace_geometry as T,vac_runway_axes as A,vac_runway_table as R,vac_circuit_indications as C
from test_vac_auto_circuits import fixture
from test_vac_complex_traces import complex_path,stroke

def data():
 v=fixture();v['objects'].append({'ref':'L99','stroke':True,'fill':False,'linewidth':3,'stroking_color':[0,0,0],'path':[['m',[130,100]],['l',[230,100]]]});records=[{'text':text,'x':x,'y':y} for text,x,y in [('091°',125,100),('271°',235,100),('RWY',20,300),('QFU',55,300),('09',22,320),('091',55,320),('27',22,332),('271',55,332)]];bounds=[0,0,350,250];table=R.read(records,sha256='a'*64,page=1);axes=A.read(v['objects'],records,bounds=bounds,sha256='a'*64,page=1,table=table);traces=T.read(v['objects'],records,'VISUAL LANDING',bounds=bounds,sha256='a'*64,page=1,size=[400,500],kind='VAC');return traces,axes

class CircuitIndications(unittest.TestCase):
 def test_two_hands_keep_separate_native_paths_and_no_default_altitude(self):
  traces,axes=data();r=C.read(traces,axes,icao='ZZZZ',kind='VAC');self.assertEqual({(x['runway'],x['hand']) for x in r['rows']},{('09','MG'),('09','MD')})
  for row in r['rows']:
   self.assertEqual(row['handMethod'],'published_final_turn_glyph');self.assertIsNone(row['altitudeFt']);self.assertTrue(row['requiresReview']);self.assertEqual(row['source']['runwayEvidence'][0]['source']['runway'][0]['page'],1);self.assertEqual(row['sha256'],'a'*64);self.assertNotIn('runwayPdfXY',row['source']);self.assertIn('circuit-geometry-unread',row['unread'])
 def test_existing_hand_rows_are_not_replaced_or_duplicated(self):
  traces,axes=data();r=C.read(traces,axes,icao='ZZZZ',kind='VAC',existing=[{'runway':'09','hand':'MG','sha256':'a'*64,'page':1}]);self.assertEqual([x['hand'] for x in r['rows']],['MD'])
 def test_no_axis_or_foreign_source_cannot_produce_a_hand(self):
  t,a=data();a['axes']=[];self.assertEqual(C.read(t,a,icao='ZZZZ',kind='VAC')['rows'],[]);a['sha256']='b'*64
  with self.assertRaises(ValueError):C.read(t,a,icao='ZZZZ',kind='VAC')
 def test_endpoint_on_finite_shaft_reads_a_glyph_without_joining_geometry(self):
  v=fixture();v['objects'][1]['path'][0][1]=[40,100];t=T.read(v['objects'],v['labels'],'VISUAL LANDING',sha256='a'*64,page=1,size=[400,500],kind='VAC');self.assertEqual({b['hand'] for b in t['directedBends']},{'MG','MD'});self.assertEqual(len(t['components']),2);self.assertEqual(t['fragments'][0]['pdfXY'][-1],[60,100])
 def test_explicit_closed_source_loop_direction_is_only_candidate_evidence(self):
  v=fixture();arrow=v['objects'][0]
  for c in arrow['path']:
   for p in c[1:]:p[0]-=10;p[1]-=40
  objects=[arrow,stroke('C20',complex_path())];t=T.read(objects,[],'VISUAL LANDING',sha256='a'*64,page=1,size=[400,500],kind='VAC');self.assertEqual(len(t['directedBends']),1);self.assertEqual(t['directedBends'][0]['family'],'loop-fragment');self.assertEqual(t['directedBends'][0]['hand'],'MD');self.assertAlmostEqual(t['directedBends'][0]['signedTurnDegrees'],360);self.assertEqual(t['verdict'],'doute');self.assertFalse(t['complete'])
 def test_exact_native_output_bound_then_one_beyond(self):
  t,a=data();r=C.read(t,a,icao='ZZZZ',kind='VAC');n=len(json.dumps(r,ensure_ascii=False,allow_nan=False,separators=(',',':')))
  with patch.object(C,'MAX_OUTPUT',n):self.assertEqual(C.read(t,a,icao='ZZZZ',kind='VAC'),r)
  with patch.object(C,'MAX_OUTPUT',n-1):
   with self.assertRaises(ValueError):C.read(t,a,icao='ZZZZ',kind='VAC')
 def test_actual_bend_and_existing_row_limits_then_one_beyond(self):
  t,a=data();template=copy.deepcopy(t['directedBends'][0]);fragment=copy.deepcopy(next(f for f in t['fragments'] if f['id']==template['fragment']));arrow=copy.deepcopy(t['arrows'][0]);t['fragments']=[];t['arrows']=[];t['directedBends']=[]
  for i in range(4):t['fragments'].append(dict(copy.deepcopy(fragment),id=f'C{200+i}:0',objectRef=f'C{200+i}'))
  for i in range(64):
   t['arrows'].append(dict(copy.deepcopy(arrow),objectRef=f'C{1000+i}'))
   for j in range(4):t['directedBends'].append(dict(copy.deepcopy(template),fragment=f'C{200+j}:0',arrowRef=f'C{1000+i}'))
  self.assertEqual(len(t['directedBends']),C.MAX_BENDS);self.assertEqual(C.read(t,a,icao='ZZZZ',kind='VAC')['stats']['candidates'],C.MAX_BENDS);t['directedBends'].append(copy.deepcopy(template))
  with self.assertRaises(ValueError):C.read(t,a,icao='ZZZZ',kind='VAC')
  t,a=data();old=[{'runway':f'{i:02d}','hand':'MD','sha256':'a'*64,'page':1} for i in range(1,33)];self.assertEqual(C.read(t,a,icao='ZZZZ',kind='VAC',existing=old)['rows'],[])
  with self.assertRaises(ValueError):C.read(t,a,icao='ZZZZ',kind='VAC',existing=old+[old[0]])
 def test_disk_state_does_not_change_source_fact_bytes(self):
  import tempfile
  t,a=data();expected=json.dumps(C.read(t,a,icao='ZZZZ',kind='VAC'),sort_keys=True).encode()
  with tempfile.TemporaryDirectory() as name:
   root=pathlib.Path(name)
   for family in ('previous','proc/2030-06-06','sia/base','sia/vfr','local/charts'):
    p=root/family;p.mkdir(parents=True,exist_ok=True);(p/'ZZZZ.json').write_text('{invented invalid previous product',encoding='utf-8');self.assertEqual(json.dumps(C.read(t,a,icao='ZZZZ',kind='VAC'),sort_keys=True).encode(),expected)
 def test_no_file_or_base_dependency(self):
  import builtins
  t,a=data()
  with patch.object(builtins,'open',side_effect=AssertionError('unexpected disk access')):self.assertEqual(C.read(t,a,icao='ZZZZ',kind='VAC'),C.read(t,a,icao='ZZZZ',kind='VAC'))

if __name__=='__main__':unittest.main()
