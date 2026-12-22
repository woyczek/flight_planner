"""Invented source evidence: entry signs stay metadata through transport."""
import copy,json,pathlib,sys,unittest
ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'tools'),str(ROOT/'tools/report-vfr'),str(ROOT/'tests')]
import vac_drawn_tracks as M,vac_trace_geometry as T,pdf_vac_child as C,aero_chart_local as L
from test_vac_drawn_tracks import inputs,line,word
from test_vac_complex_traces import stroke,complex_path
from test_vac_arrow_path_turns import dart
SHA='a'*64
class EntryDelivery(unittest.TestCase):
 def thin(self,objects):
  d=inputs(objects);d['native']=objects;d['additional']=[{'ink':'black','family':'thin-dash','report':T.read(objects,[],'VISUAL LANDING',sha256=SHA,page=2,size=[500,500],kind='VAC',styles='published',stroke_family='thin-dash')}];return d
 def test_short_dashed_entry_with_native_dart_is_metadata(self):
  curve=stroke('C0',[['m',[100,100]],['c',[115,100],[125,110],[125,125]]]);curve.update(linewidth=.56,dash=([4,2],0))
  r=M.read(**self.thin([curve,dart('C1',[125,130],[0,1])]))
  self.assertFalse(r['traces']);self.assertEqual(len(r['entryIndications']),1);self.assertFalse(r['entryIndications'][0]['drawable'])
 def test_no_dart_does_not_invent_a_hand(self):
  curve=stroke('C0',[['m',[100,100]],['c',[115,100],[125,110],[125,125]]]);curve.update(linewidth=.56,dash=([4,2],0))
  r=M.read(**self.thin([curve]));self.assertFalse(r['entryIndications']);self.assertTrue(r['traces'])
 def test_large_closed_flight_loop_is_preserved(self):
  r=M.read(**inputs([stroke('C0',complex_path()),dart('C1',[140,100],[0,1])]))
  self.assertTrue(r['traces'][0]['closed'])
 def test_fork_branch_joining_existing_terminal_shaft_is_metadata(self):
  objects=[stroke('C0',[['m',[100,100]],['c',[155,100],[200,145],[200,200]],['l',[200,250]]]),dart('C1',[200,255],[0,1]),stroke('C2',[['m',[235,210]],['c',[215,210],[200,225],[200,240]]])]
  r=M.read(**inputs(objects));self.assertFalse(r['traces']);self.assertEqual(len(r['entryIndications']),2);self.assertEqual(r['entryIndications'][1]['source']['junctionTo'],'C0:0')
 def test_no_junction_no_borrowed_arrow(self):
  objects=[stroke('C0',[['m',[100,100]],['c',[155,100],[200,145],[200,200]],['l',[200,250]]]),dart('C1',[200,255],[0,1]),stroke('C2',[['m',[245,210]],['c',[225,210],[210,225],[210,240]]])]
  r=M.read(**inputs(objects));self.assertEqual(len(r['traces']),1);self.assertEqual(len(r['entryIndications']),1)
 def test_named_source_circle_masks_only_facing_continuation(self):
  from test_vac_cartographic_symbols import circle
  for label,want in [('EA',1),('',2)]:
   objects=[line('L0',[20,100],[90,100]),line('L1',[110,100],[180,100]),circle('C0',(100,100),9)]
   d=inputs(objects,[word(label,[96,97,104,103])] if label else []);d['native']=objects;r=M.read(**d);self.assertEqual(len(r['traces']),want)
   if label:self.assertEqual(r['traces'][0]['reconstructions'][0]['mask']['text'],'EA')
 def test_reporting_triangle_can_mask_a_small_bend_but_not_a_crossing(self):
  import math
  for angle,want in [(15,1),(20,1),(25,2)]:
   x=100+math.sin(math.radians(angle))*50;y=104+math.cos(math.radians(angle))*50
   tri=stroke('C0',[['m',[96,96]],['l',[104,96]],['l',[100,103]],['h']]);tri.update(fill=True,non_stroking_color=[0,0,0],linewidth=.5)
   objects=[line('L0',[100,40],[100,95]),line('L1',[100,104],[x,y]),tri];d=inputs(objects);d['native']=objects;r=M.read(**d);self.assertEqual(len(r['traces']),want)
   if want==1:self.assertEqual(r['traces'][0]['reconstructions'][0]['kind'],'source-triangle-mask')
 def test_distinct_source_categories_and_cotes_survive_parent(self):
  rows=[]
  for typ,alt,hgt in [('glider',1600,1100),('powered-aircraft',1900,1400)]:
   rows.append({'hand':'MG','runways':['23'],'source':{'sha256':SHA},'metadata':{'runways':['23'],'hands':['MG'],'phase':None,'aircraftTypes':[typ],'aircraftScope':'explicit','aircraftBasis':'trace','altitudes':[{'altitudeFt':alt,'heightFt':hgt,'unread':[]} ]}})
  p={'pdfPage':2,'circuits':[{'id':'ZZZZ:23:MG:auto-p2','runway':'23','hand':'MG','page':2,'sha256':SHA,'handMethod':C.METHOD,'status':'check'}],'traceModel':{'entryIndications':rows}}
  out=C.circuits_of(p,51);L.check_circuits(out)
  self.assertEqual(len(out['rows']),1);self.assertEqual([(d['aircraftTypes'],d['altitudeFt'],d['heightFt'])for d in out['rows'][0]['details']],[(['glider'],1600,1100),(['powered-aircraft'],1900,1400)])
  self.assertNotIn('pointsPdf',out['rows'][0])
 def test_unqualified_branch_cannot_introduce_a_new_public_hand(self):
  p={'pdfPage':2,'circuits':[],'traceModel':{'entryIndications':[{'hand':'MD','runways':['23'],'source':{'sha256':SHA},'metadata':{}}]}}
  self.assertEqual(C.circuits_of(p,51)['rows'],[])
 def test_details_exact_limit_and_one_over(self):
  for count in (8,9):
   entries=[{'hand':'MG','runways':['23'],'source':{'sha256':SHA},'metadata':{'runways':['23'],'hands':['MG'],'phase':None,'aircraftTypes':['glider'],'aircraftScope':'explicit','aircraftBasis':'trace','altitudes':[{'altitudeFt':1500+i,'heightFt':1000,'unread':[]}]}}for i in range(count)]
   p={'pdfPage':2,'circuits':[{'id':'ZZZZ:23:MG:auto-p2','runway':'23','hand':'MG','page':2,'sha256':SHA,'handMethod':C.METHOD,'status':'check'}],'traceModel':{'entryIndications':entries}}
   r=C.circuits_of(p,51);L.check_circuits(r)
   if count==8:self.assertEqual(len(r['rows'][0]['details']),8)
   else:self.assertEqual(r['rows'],[]);self.assertEqual(r['unread'],['circuit-unread'])
 def test_invalid_details_refused(self):
  good={'reading':51,'rows':[{'id':'ZZZZ:23:MG:auto-p2','runway':'23','hand':'MG','page':2,'sha256':SHA,'handMethod':C.METHOD,'status':'check','details':[{'aircraftTypes':['glider'],'aircraftBasis':'trace','altitudeFt':1600,'heightFt':1100}]}],'unread':[]}
  for key,value in [('aircraftTypes',[]),('aircraftTypes',['unknown']),('heightFt',2000),('altitudeFt',True),('aircraftBasis','guessed')]:
   bad=copy.deepcopy(good);bad['rows'][0]['details'][0][key]=value
   with self.assertRaises(Exception):L.check_circuits(bad)
if __name__=='__main__':unittest.main()
