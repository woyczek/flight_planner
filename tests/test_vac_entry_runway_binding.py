"""Invented source-only runway bindings for metadata-only entry indications."""
import copy,pathlib,sys,unittest
sys.path[:0]=[str(pathlib.Path(__file__).resolve().parents[1]/'tools/report-vfr'),str(pathlib.Path(__file__).parent)]
import vac_drawn_tracks as M
from test_vac_drawn_tracks import inputs,stroke,dart,word,SHA

def row(runway='08L',hand='MD',ref='C0',sha=SHA):return {'id':'invented-native-turn','runway':runway,'hand':hand,'sha256':sha,'page':2,'chartKind':'VAC','source':{'turnRef':ref}}
def case(extra=(),words=()):return inputs([stroke('C0',[['m',[100,100]],['c',[155,100],[200,145],[200,200]]]),dart('C1',[200,190],[0,1]),*extra],words)

class RunwayBinding(unittest.TestCase):
 def test_same_source_turn_names_the_entry_without_plotting_it(self):
  d=case();d['turns']=[row()];r=M.read(**d);self.assertEqual(r['traces'],[]);e=r['entryIndications'][0];self.assertEqual(e['runways'],['08L']);self.assertEqual(e['metadata']['runways'],['08L']);proof=e['metadata']['runwayEvidence'][0];self.assertEqual(proof['source']['fragments'],['C0:0']);self.assertEqual(proof['source']['sha256'],SHA);self.assertFalse(e['drawable'])
 def test_other_hand_or_another_source_fragment_does_not_bind(self):
  for turn in [row(hand='MG'),row(ref='C99')]:
   d=case();d['turns']=[turn];self.assertEqual(M.read(**d)['entryIndications'][0]['runways'],[])
 def test_unhashed_legacy_indication_is_not_new_runway_proof(self):
  d=case();d['turns']=[row(sha=None)];self.assertEqual(M.read(**d)['entryIndications'][0]['runways'],[])
 def test_two_runways_are_kept_as_candidates_without_choosing_one(self):
  d=case();d['turns']=[row(),row('09R')];e=M.read(**d)['entryIndications'][0];self.assertEqual(e['runways'],[]);self.assertEqual(e['runwayCandidates'],['08L','09R']);self.assertIn('runway-binding-ambiguous',e['metadata']['unread']);self.assertEqual(len(e['metadata']['runwayEvidence']),2)
 def test_multisubpath_object_does_not_transfer_a_whole_object_binding(self):
  d=inputs([stroke('C0',[['m',[100,100]],['c',[155,100],[200,145],[200,200]],['m',[250,250]],['l',[300,250]]]),dart('C1',[200,190],[0,1])]);d['turns']=[row()];e=M.read(**d)['entryIndications'][0];self.assertEqual(e['runways'],[])
  d['turns']=[row(ref='C0:0')];self.assertEqual(M.read(**d)['entryIndications'][0]['runways'],['08L'])
 def test_aircraft_category_and_entry_hand_survive_binding(self):
  d=case(words=[word('ULM',[100,96,125,104])]);d['turns']=[row()];e=M.read(**d)['entryIndications'][0];self.assertEqual(e['metadata']['aircraftTypes'],['ultralight']);self.assertEqual(e['hand'],'MD');self.assertEqual(e['runways'],['08L'])
 def test_foreign_page_or_document_refuses_before_binding(self):
  for field,value in [('sha256','b'*64),('page',3)]:
   d=case();t=row();t[field]=value;d['turns']=[t]
   with self.assertRaises(ValueError):M.read(**d)
 def test_replay_is_pure_and_order_of_rows_does_not_choose_a_runway(self):
  d=case();d['turns']=[row(),row()];before=copy.deepcopy(d);a=M.read(**d);self.assertEqual(M.read(**d),a);self.assertEqual(d,before);self.assertEqual(a['entryIndications'][0]['runways'],['08L'])
 def test_one_runway_keeps_two_aircraft_specific_hands_without_merging(self):
  objects=[stroke('C0',[['m',[100,100]],['c',[155,100],[200,145],[200,200]]]),dart('C1',[200,190],[0,1]),stroke('C2',[['m',[400,100]],['c',[345,100],[300,145],[300,200]]]),dart('C3',[300,190],[0,1])]
  d=inputs(objects,[word('ULM',[100,96,125,104]),word('Gliders',[385,96,410,104])]);d['turns']=[row(),row(hand='MG',ref='C2')];r=M.read(**d);self.assertEqual(r['traces'],[]);self.assertEqual(len(r['entryIndications']),2)
  self.assertEqual({(e['hand'],tuple(e['metadata']['aircraftTypes']),tuple(e['runways'])) for e in r['entryIndications']},{('MD',('ultralight',),('08L',)),('MG',('glider',),('08L',))})

 def test_reviewed_reading_without_turn_inputs_does_not_depend_on_automatic_epoch(self):
  import tempfile,json,vac_auto as A
  from unittest.mock import patch
  from vac_reviewed import read as reviewed
  from test_vac_drawn_track_readers import setup
  from test_vac_complex_traces import complex_path
  with tempfile.TemporaryDirectory() as name:
   entry,seeds=setup(pathlib.Path(name),[stroke('C0',complex_path())])
   with patch.object(A,'CIRCUIT_READING',37):before=reviewed(entry,seeds)
   with patch.object(A,'CIRCUIT_READING',38):after=reviewed(entry,seeds)
   self.assertEqual(json.dumps(before,sort_keys=True),json.dumps(after,sort_keys=True))

if __name__=='__main__':unittest.main()
