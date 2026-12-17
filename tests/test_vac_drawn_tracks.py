"""Invented source drawings for the VAC/VACH trace/entry contract."""
import copy,json,math,pathlib,sys,unittest
sys.path[:0]=[str(pathlib.Path(__file__).resolve().parents[1]/'tools/report-vfr'),str(pathlib.Path(__file__).parent)]
import vac_drawn_tracks as M,vac_trace_geometry as T
from test_vac_complex_traces import stroke,complex_path
from test_vac_arrow_path_turns import dart
SHA='a'*64

def inputs(objects,words=(),kind='VAC',text='VISUAL LANDING ALT / HGT : ft',additional=()):
 return {'tracks':{ink:T.read(objects,[],text,sha256=SHA,page=2,size=[500,500],kind=kind,ink=ink,styles='published') for ink in ('black','green','purple')},'words':{'sha256':SHA,'page':2,'words':list(words)},'glyphs':[],'sha256':SHA,'page':2,'kind':kind,'text':text,'reader_version':36,'additional':additional}

def line(ref,a,b,ink='black',width=1.4,dash=None):
 o=stroke(ref,[['m',a],['l',b]]);o.update(linewidth=width,dash=(dash or [],0),stroking_color={'black':[0,0,0],'green':[0,.8,0],'purple':[.7,0,.7]}[ink]);return o

def word(text,box):return {'text':text,'box':box}

class DrawnTracks(unittest.TestCase):
 def test_curved_entry_is_metadata_and_never_a_drawable_trace(self):
  objects=[stroke('C0',[['m',[100,100]],['c',[155,100],[200,145],[200,200]]]),dart('C1',[200,190],[0,1])];r=M.read(**inputs(objects));self.assertEqual(r['traces'],[]);self.assertEqual(len(r['entryIndications']),1);e=r['entryIndications'][0];self.assertEqual(e['hand'],'MD');self.assertFalse(e['drawable']);self.assertNotIn('pointsPdf',e);self.assertNotIn('paths',e);self.assertEqual(e['source']['fragments'],['C0:0'])
 def test_reflected_entry_has_left_hand_metadata(self):
  o=stroke('C0',[['m',[200,100]],['c',[145,100],[100,145],[100,200]]]);r=M.read(**inputs([o,dart('C1',[100,190],[0,1])]));self.assertEqual(r['entryIndications'][0]['hand'],'MG');self.assertEqual(r['traces'],[])
 def test_complete_native_loop_stays_drawn_despite_direction_arrow(self):
  objects=[stroke('C0',complex_path()),dart('C1',[140,100],[0,1])];r=M.read(**inputs(objects));self.assertEqual(len(r['traces']),1);self.assertTrue(r['traces'][0]['closed']);self.assertEqual(r['traces'][0]['geometryCompleteness'],'complete');self.assertLessEqual(len(r['traces'][0]['pointsPdf']),15)
 def test_plain_open_trace_is_partial_with_all_aircraft_default(self):
  r=M.read(**inputs([line('L0',[20,100],[80,100])]));t=r['traces'][0];self.assertEqual(t['pointsPdf'],[[20,100],[80,100]]);self.assertEqual(t['metadata']['aircraftTypes'],['all']);self.assertEqual(t['metadata']['aircraftScope'],'default-all');self.assertEqual(t['geometryCompleteness'],'partial')
 def test_source_green_is_helicopter_and_purple_is_departure(self):
  for ink,typ,phase in [('green','helicopter',None),('purple','all','departure')]:
   t=M.read(**inputs([line('L0',[20,100],[80,100],ink)]))['traces'][0];self.assertEqual(t['metadata']['aircraftTypes'],[typ]);self.assertEqual(t['metadata']['phase'],phase)
 def test_real_text_mask_continuation_is_reconstructed_and_labelled(self):
  d=inputs([line('L0',[20,100],[94,100]),line('L1',[112,100],[180,100])],[word('DEP',[96,96,110,104])]);r=M.read(**d);self.assertEqual(len(r['traces']),1);t=r['traces'][0];self.assertEqual(t['pointsPdf'],[[20,100],[180,100]]);self.assertEqual(t['metadata']['phase'],'departure');self.assertEqual(t['reconstructions'][0]['sourceEndpoints'],[[94,100],[112,100]]);self.assertTrue(t['reconstructions'][0]['reconstructed']);self.assertEqual(t['reconstructions'][0]['mask']['text'],'DEP')
 def test_no_mask_no_reconstruction_and_no_nearest_path_guess(self):
  t=M.read(**inputs([line('L0',[20,100],[94,100]),line('L1',[112,100],[180,100])]))['traces'];self.assertEqual(len(t),2);self.assertTrue(all(not x['reconstructions'] for x in t))
 def test_crossing_never_creates_a_junction(self):
  r=M.read(**inputs([line('L0',[20,100],[180,100]),line('L1',[100,20],[100,180])]));self.assertEqual(len(r['traces']),2)
 def test_opposed_or_offset_lines_are_not_joined_by_text_proximity(self):
  for a,b in [([112,120],[180,120]),([112,100],[112,180])]:
   r=M.read(**inputs([line('L0',[20,100],[94,100]),line('L1',a,b)],[word('1500',[90,90,120,125])]));self.assertEqual(len(r['traces']),2)
 def test_altitude_height_pair_has_unit_and_source_but_no_invented_reference(self):
  t=M.read(**inputs([line('L0',[20,100],[180,100])],[word('1500',[70,91,92,99]),word('(1000)',[94,91,122,99])]))['traces'][0];a=t['metadata']['altitudes'][0];self.assertEqual((a['altitudeFt'],a['heightFt']),(1500,1000));self.assertIsNone(a['altitudeReference']);self.assertIsNone(a['heightReference']);self.assertEqual(a['source']['sha256'],SHA);self.assertEqual(a['source']['page'],2)
 def test_unknown_unit_keeps_unread_numeric_evidence(self):
  t=M.read(**inputs([line('L0',[20,100],[180,100])],[word('1500 (1000)',[70,91,122,99])],text='VISUAL LANDING'))['traces'][0];a=t['metadata']['altitudes'][0];self.assertIsNone(a['altitudeFt']);self.assertIn('altitude-unit-unread',a['unread'])
 def test_source_types_and_restrictions_do_not_create_permissions(self):
  for text,typ in [('ULM bases','ultralight'),('Planeurs','glider'),('Towing ACFT','towing')]:
   t=M.read(**inputs([line('L0',[20,100],[180,100])],[word(text,[70,91,120,99])]))['traces'][0];self.assertEqual(t['metadata']['aircraftTypes'],[typ]);self.assertTrue(t['requiresReview'])
  t=M.read(**inputs([line('L0',[20,100],[180,100])],[word('No gliders',[70,91,120,99])]))['traces'][0];self.assertEqual(t['metadata']['aircraftTypes'],['all']);self.assertTrue(any('condition-not-interpreted' in a['unread'] for a in t['metadata']['additionalIndications']))
 def test_more_than_15_source_points_never_returns_a_truncated_prefix(self):
  r=M.read(**inputs([stroke('C0',complex_path())]));t=r['traces'][0];self.assertLessEqual(len(t['pointsPdf']),15);self.assertGreater(t['sourcePointCount'],15);self.assertEqual(t['pointsPdf'][0],t['pointsPdf'][-1]);self.assertGreaterEqual(t['simplification']['maxDeviationPdfPt'],0)
 def test_thin_published_track_is_not_an_entry_mark(self):
  objects=[dict(stroke('C0',[['m',[100,100]],['c',[155,100],[200,145],[200,200]]]),linewidth=.56,dash=([4,2],0)),dart('C1',[200,190],[0,1])];d=inputs(objects);report=T.read(objects,[],d['text'],sha256=SHA,page=2,size=[500,500],kind='VAC',styles='published',stroke_family='thin-dash');d['additional']=[{'ink':'black','family':'thin-dash','report':report}];r=M.read(**d);self.assertEqual(len(r['traces']),1);self.assertEqual(r['entryIndications'],[])
 def test_replay_does_not_change_source_or_depend_on_dictionary_order(self):
  d=inputs([line('L0',[20,100],[180,100])]);saved=copy.deepcopy(d);a=M.read(**d);b=M.read(**d);self.assertEqual(json.dumps(a,sort_keys=True),json.dumps(b,sort_keys=True));self.assertEqual(d,saved);d['tracks']=dict(reversed(list(d['tracks'].items())));self.assertEqual(a,M.read(**d))
 def test_foreign_page_or_document_is_refused(self):
  for field,value in [('sha256','b'*64),('page',3)]:
   d=inputs([line('L0',[20,100],[180,100])]);d['words'][field]=value
   with self.assertRaises(ValueError):M.read(**d)

 def test_symbol_mask_reconstructs_a_unique_facing_gap_and_keeps_source_proof(self):
  d=inputs([line('L0',[20,100],[90,100]),line('L1',[110,100],[180,100])]);d['glyphs']=[{'sha256':SHA,'page':2,'symbols':[{'id':'C50','aircraftKind':'glider','tailPdf':[92,100],'nosePdf':[108,100],'footprintPdf':[88,96,112,104]}]}];r=M.read(**d)
  self.assertEqual(len(r['traces']),1);self.assertEqual(r['traces'][0]['reconstructions'][0]['kind'],'aircraft-symbol-mask');self.assertEqual(r['traces'][0]['metadata']['aircraftTypes'],['glider'])
 def test_unknown_caption_is_literal_evidence_not_a_silent_drop(self):
  r=M.read(**inputs([line('L0',[20,100],[180,100])],[word('Invented special category',[70,91,122,99])]));m=r['traces'][0]['metadata'];self.assertEqual(m['aircraftTypes'],['all']);self.assertEqual(m['additionalIndications'][0]['text'],'Invented special category');self.assertIn('caption-role-unqualified',m['unread'])
 def test_short_unqualified_right_angle_is_not_a_drawable_circuit(self):
  r=M.read(**inputs([stroke('C0',[['m',[100,100]],['l',[102,100]],['l',[102,104]]])]));self.assertEqual(r['traces'],[]);self.assertEqual(r['unresolved'][0]['reason'],'short-symbol-or-track-unqualified')

 def test_vach_heading_category_needs_a_positioned_source_heading_not_a_body_mention(self):
  for y,expected in [(30,['helicopter']),(300,['all'])]:
   d=inputs([line('L0',[20,200],[180,200])],[word('HELIPORT',[20,y,80,y+8])],kind='VACH',text='VISUAL LANDING HELIPORT');r=M.read(**d);self.assertEqual(r['traces'][0]['metadata']['aircraftTypes'],expected)

class AdditionalContract(unittest.TestCase):
 def test_shared_arrow_supported_by_two_dashes_is_metadata_for_each(self):
  a=stroke('C0',[['m',[100,100]],['c',[155,100],[200,145],[200,200]]]);b=copy.deepcopy(a);b.update(ref='C2',dash=([6,3],0));r=M.read(**inputs([a,b,dart('C1',[200,190],[0,1])]))
  self.assertEqual(r['traces'],[]);self.assertEqual(len(r['entryIndications']),2)
 def test_approach_route_with_bend_is_not_a_landing_entry(self):
  o=stroke('C0',[['m',[100,100]],['c',[155,100],[200,145],[200,200]]]);r=M.read(**inputs([o,dart('C1',[200,190],[0,1])],text='VISUAL APPROACH'))
  self.assertEqual(len(r['traces']),1);self.assertEqual(r['entryIndications'],[])
 def test_two_metadata_hands_do_not_create_full_circuit_geometry(self):
  a=stroke('C0',[['m',[100,100]],['c',[155,100],[200,145],[200,200]]]);b=stroke('C2',[['m',[300,100]],['c',[245,100],[200,145],[200,200]]]);r=M.read(**inputs([a,b,dart('C1',[200,190],[0,1])]))
  self.assertEqual(r['traces'],[]);self.assertEqual({e['hand'] for e in r['entryIndications']},{'MG','MD'})
 def test_legend_sample_is_not_a_flight_and_types_its_exact_dash_family(self):
  d=inputs([line('L0',[20,20],[50,20],dash=[4,2]),line('L1',[20,100],[180,100],dash=[4,2]),line('L2',[20,160],[180,160],dash=[6,3])],[word('Home based ULM',[54,15,115,23])]);r=M.read(**d)
  self.assertEqual(len(r['legends']),1);self.assertEqual(len(r['traces']),2);by={t['source']['fragments'][0]:t for t in r['traces']};self.assertEqual(by['L1:0']['metadata']['aircraftTypes'],['ultralight']);self.assertEqual(by['L2:0']['metadata']['aircraftTypes'],['all'])
 def test_nearby_text_cannot_join_different_stroke_categories(self):
  r=M.read(**inputs([line('L0',[20,100],[94,100]),line('L1',[112,100],[180,100],'purple')],[word('DEP',[96,96,110,104])]));self.assertEqual(len(r['traces']),2)
 def test_vach_remains_distinct_and_source_green_has_rotorcraft_scope(self):
  r=M.read(**inputs([line('L0',[20,100],[180,100],'green')],kind='VACH'));self.assertEqual(r['chartKind'],'VACH');self.assertEqual(r['traces'][0]['metadata']['aircraftTypes'],['helicopter'])
 def test_mask_boundary_exactly_80_then_over(self):
  for gap,count in [(80,1),(80.001,2)]:
   r=M.read(**inputs([line('L0',[20,100],[90,100]),line('L1',[90+gap,100],[250,100])],[word('DEP',[90,96,90+gap,104])]));self.assertEqual(len(r['traces']),count)
 def test_unmatched_and_foreign_glyphs_do_not_repair_geometry(self):
  d=inputs([line('L0',[20,100],[90,100]),line('L1',[110,100],[180,100])]);d['glyphs']=[{'sha256':'b'*64,'page':2,'symbols':[]}]
  with self.assertRaises(ValueError):M.read(**d)
 def test_projected_primary_features_have_at_most_15_points_and_no_entry(self):
  import vac_auto as A
  r=M.read(**inputs([stroke('C0',complex_path()),stroke('C2',[['m',[250,100]],['c',[305,100],[350,145],[350,200]]]),dart('C3',[350,190],[0,1])]))
  features=A.drawn_features(r,{'longitude':[0,0,500,5],'latitude':[0,5,500,0]},'ZZZZ','VAC',2)
  self.assertEqual(len(features),1);self.assertLessEqual(sum(len(s['vertices']) for s in features[0]['segments']),15);self.assertEqual(features[0]['sha256'],SHA);self.assertEqual(features[0]['page'],2);self.assertFalse(features[0]['directionArrows'])
 def test_output_limit_is_explicit_and_never_returns_a_prefix(self):
  from unittest.mock import patch
  d=inputs([line('L0',[20,100],[180,100])]);size=len(json.dumps(M.read(**d),ensure_ascii=False,allow_nan=False,separators=(',',':')))
  with patch.object(M,'MAX_OUTPUT',size):M.read(**d)
  with patch.object(M,'MAX_OUTPUT',size-1):
   with self.assertRaises(ValueError):M.read(**d)


if __name__=='__main__':unittest.main()
