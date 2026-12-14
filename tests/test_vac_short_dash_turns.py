"""Invented thicker short-dash source turns and bounded minor inflections."""
import copy,json,math,pathlib,sys,tempfile,unittest
from unittest.mock import patch
sys.path[:0]=[str(pathlib.Path(__file__).resolve().parents[1]/'tools/report-vfr'),str(pathlib.Path(__file__).parent)]
import vac_trace_geometry as T,vac_published_turns as P,vac_auto as A
from test_vac_auto_circuits import fixture
from test_vac_published_turns import pdf
from test_vac_complex_traces import stroke
from test_vac_arrow_path_turns import dart
SHA='a'*64

def source():
 v=fixture();v['objects'][2]['linewidth']=2.2;v['objects'][2]['dash']=([.022,4.4],0);return v

def trace(v=None,**kw):
 v=source() if v is None else v
 return T.read(v['objects'],v['labels'],v['text'],sha256=SHA,page=1,size=[1000,1000],kind='VAC',styles='published',stroke_family=kw.pop('stroke_family','short-dash'),**kw)

def inflection(deg):
 p=[120+20*math.cos(math.radians(deg)),100+20*math.sin(math.radians(deg))];end=[p[0],p[1]-40];obj=dict(stroke('C0',[['m',[100,100]],['l',[120,100]],['l',p],['l',end]]),linewidth=2.2,dash=([.022,4.4],0));arrow=dart('C1',[end[0],end[1]+5],[0,-1]);return {'text':'VISUAL LANDING','objects':[obj,arrow],'labels':[{'text':'36','x':end[0],'y':end[1]-5},{'text':'360°','x':end[0],'y':end[1]-15}]}

class ShortDashTurns(unittest.TestCase):
 def test_new_family_reads_both_hands_with_exact_native_width_and_pattern(self):
  v=source();saved=copy.deepcopy(v);t=trace(v);rows=P.read(t,icao='ZZZZ',kind='VAC')['rows'];self.assertEqual(v,saved);self.assertEqual({x['hand'] for x in rows},{'MG','MD'});f=next(x for x in t['fragments'] if x['objectRef']=='C1');self.assertEqual(f['strokeWidthPt'],2.2);self.assertEqual(f['strokePattern'],{'array':[.022,4.4],'phase':0});self.assertTrue(all(x['requiresReview'] for x in rows))
 def test_standard_family_remains_unchanged_and_does_not_read_thick_dashes(self):
  t=trace(stroke_family='standard');self.assertFalse(any(f['objectRef']=='C1' for f in t['fragments']));self.assertEqual({x['hand'] for x in P.read(t,icao='ZZZZ',kind='VAC')['rows']},{'MD'})
 def test_width_and_relative_pattern_exact_edges_and_next_values(self):
  for w in [2.1,2.4]:
   v=source();v['objects'][2].update(linewidth=w,dash=([.1*w,1.5*w],0));self.assertTrue(any(f['objectRef']=='C1' for f in trace(v)['fragments']));v['objects'][2]['dash']=([.1*w,3*w],0);self.assertTrue(any(f['objectRef']=='C1' for f in trace(v)['fragments']))
  for w,dash in [(2.09999,([.02,4.4],0)),(2.40001,([.02,4.4],0)),(2.2,([.220001,4.4],0)),(2.2,([.02,3.29999],0)),(2.2,([.02,6.60001],0)),(2.2,([0,4.4],0))]:
   v=source();v['objects'][2].update(linewidth=w,dash=dash);self.assertFalse(any(f['objectRef']=='C1' for f in trace(v)['fragments']))
 def test_minor_counterturn_at_20_degrees_is_retained_and_next_value_refuses(self):
  t=trace(inflection(20));rows=P.read(t,icao='ZZZZ',kind='VAC')['rows'];self.assertEqual([(r['runway'],r['hand']) for r in rows],[('36','MG')]);b=t['directedBends'][0];self.assertEqual(b['curveRule'],'short-dash-bounded-inflection');self.assertEqual(b['counterTurnDegrees'],20)
  self.assertEqual(P.read(trace(inflection(20.000001)),icao='ZZZZ',kind='VAC')['rows'],[])
 def test_many_small_counterturns_cannot_evade_the_cumulative_bound(self):
  path=[['m',[100,100]]];last=[100,100]
  for i in range(60):
   for angle in [math.radians(.4),0]:
    last=[last[0]+2*math.cos(angle),last[1]+2*math.sin(angle)];path.append(['l',last])
  end=[last[0],last[1]-40];path.append(['l',end]);obj=dict(stroke('C0',path),linewidth=2.2,dash=([.022,4.4],0));v={'text':'VISUAL LANDING','objects':[obj,dart('C1',[end[0],end[1]+5],[0,-1])],'labels':[{'text':'36','x':end[0],'y':end[1]-5},{'text':'360°','x':end[0],'y':end[1]-15}]};t=trace(v);self.assertEqual(P.read(t,icao='ZZZZ',kind='VAC')['rows'],[]);self.assertTrue(t['fragments'])
 def test_bad_phase_is_counted_and_unknown_selector_refuses(self):
  v=source();v['objects'][2]['dash']=([.022,4.4],-1);self.assertIn({'objectRef':'C1','reason':'unsupported-stroke-pattern'},trace(v)['rejected'])
  with self.assertRaises(ValueError):trace(stroke_family='anything')
  v=source()
  with self.assertRaises(ValueError):T.read(v['objects'],v['labels'],v['text'],sha256=SHA,page=1,size=[360,300],kind='VAC',stroke_family='short-dash')
 def test_missing_arrow_or_printed_runway_does_not_give_a_default_hand(self):
  v=source();v['objects']=[o for o in v['objects'] if o['ref']!='C0'];self.assertEqual(P.read(trace(v),icao='ZZZZ',kind='VAC')['rows'],[]);v=source();v['labels'][1]['text']='130?';self.assertEqual(P.read(trace(v),icao='ZZZZ',kind='VAC')['rows'],[])
 def test_exact_work_and_output_bounds_then_one_less(self):
  v=source();r=trace(v);n=len(json.dumps(r,ensure_ascii=False,allow_nan=False,separators=(',',':')))
  with patch.object(T,'MAX_CHECKS',r['stats']['checks']),patch.object(T,'MAX_OUTPUT_CHARS',n):self.assertEqual(trace(v),r)
  for key,val in [('MAX_CHECKS',r['stats']['checks']-1),('MAX_OUTPUT_CHARS',n-1)]:
   with patch.object(T,key,val),self.assertRaises(ValueError):trace(v)
 def test_complete_source_pdf_both_apis_keep_short_dash_and_solid_separate(self):
  with tempfile.TemporaryDirectory() as name:
   p=pathlib.Path(name)/'invented.pdf';p.write_bytes(pdf(source()));entry={'icao':'ZZZZ','sources':{'VAC':{'file':str(p)}}};out=A.extract_automatic(entry);self.assertEqual({x['hand'] for x in out['vac']['circuits']},{'MG','MD'});self.assertEqual(out['vac']['shortDashTurnCandidates'],A.automatic_seed(entry)['vac']['shortDashTurnCandidates']);self.assertTrue(any(f.get('strokeWidthPt')==2.2 for f in out['vac']['shortDashTrackCandidates']['VAC'][0]['fragments']));self.assertFalse(any(f.get('strokeWidthPt')==2.2 for f in out['vac']['publishedTrackCandidates']['VAC'][0]['fragments']));before=json.dumps(out,ensure_ascii=False,sort_keys=True);(pathlib.Path(name)/'proc').mkdir();(pathlib.Path(name)/'proc/base.json').write_text('broken base');(pathlib.Path(name)/'old.json').write_text('broken old');self.assertEqual(json.dumps(A.extract_automatic(entry),ensure_ascii=False,sort_keys=True),before)
 def test_source_output_at_bound_and_one_less_is_closed(self):
  with tempfile.TemporaryDirectory() as name:
   p=pathlib.Path(name)/'invented.pdf';p.write_bytes(pdf(source()));entry={'icao':'ZZZZ','sources':{'VAC':{'file':str(p)}}};out=A.extract_automatic(entry);v=out['vac'];n=len(json.dumps([v['shortDashTrackCandidates']['VAC'][0],v['shortDashTurnCandidates']['VAC'][0]],ensure_ascii=False,allow_nan=False,separators=(',',':')))
   with patch.object(A,'MAX_SHORT_DASH_SOURCE_CHARS',n):self.assertEqual(A.extract_automatic(entry),out)
   with patch.object(A,'MAX_SHORT_DASH_SOURCE_CHARS',n-1):bad=A.extract_automatic(entry)
   self.assertEqual(bad['vac']['shortDashTurnCandidates']['VAC'][0]['rows'],[]);self.assertIn('bound',bad['vac']['shortDashTurnCandidates']['VAC'][0]['detail']);self.assertEqual(bad['vac']['nativeTrackCandidates'],v['nativeTrackCandidates'])

if __name__=='__main__':unittest.main()
