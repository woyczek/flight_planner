"""Invented per-trace category provenance, retained through the child/page contract."""
import copy,json,pathlib,sys,types,unittest
sys.path[:0]=[str(pathlib.Path(__file__).resolve().parents[1]/'tools'),str(pathlib.Path(__file__).resolve().parents[1]/'tools/report-vfr'),str(pathlib.Path(__file__).parent)]
import vac_drawn_tracks as M
import vac_track_metadata as T
import pdf_vac_child as C
import aero_chart_local as L
from test_vac_drawn_tracks import inputs,line,word,SHA
class AircraftBasis(unittest.TestCase):
 def model(self,kind='VACH',ink='black',words=()):return M.read(**inputs([line('L0',[20,100],[180,100],ink=ink)],words,kind=kind))['traces'][0]
 def test_no_category_heading_and_trace_are_distinct_with_same_existing_types(self):
  unknown=self.model();self.assertEqual((unknown['metadata']['aircraftTypes'],unknown['metadata']['aircraftScope'],unknown['metadata']['aircraftBasis']),(['all'],'default-all','none'))
  headed=self.model(words=[word('HELIPORT',[10,10,90,20])]);m=headed['metadata'];self.assertEqual((m['aircraftTypes'],m['aircraftScope'],m['aircraftBasis']),(['helicopter'],'explicit','heading'))
  painted=self.model(ink='green');self.assertEqual(painted['metadata']['aircraftBasis'],'trace');self.assertEqual(painted['metadata']['aircraftTypes'],['helicopter'])
  caption=self.model(words=[word('Planeurs',[70,91,120,99]),word('HELIPORT',[10,10,90,20])]);self.assertEqual((caption['metadata']['aircraftTypes'],caption['metadata']['aircraftBasis']),(['glider'],'trace'))
 def test_a_legend_has_trace_basis_and_conflicts_do_not_relabel(self):
  m=self.model()['metadata'];M._legend_metadata(m,'dash',{'dash':[(('glider',),[{'text':'GLD'}])]});self.assertEqual((m['aircraftTypes'],m['aircraftBasis']),(['glider'],'trace'))
  m=self.model(words=[word('HELIPORT',[10,10,90,20])])['metadata'];M._legend_metadata(m,'dash',{'dash':[(('glider',),[{'text':'GLD'}])]});self.assertEqual((m['aircraftTypes'],m['aircraftBasis']),(['helicopter'],'heading'));self.assertIn('aircraft-category-conflict',m['unread'])
 def test_pictogram_has_trace_basis_without_using_the_page_kind(self):
  d=inputs([line('L0',[20,100],[180,100])],kind='VACH');d['glyphs']=[{'sha256':SHA,'page':2,'symbols':[{'id':'S0','aircraftKind':'fixed-wing','tailPdf':[50,100],'nosePdf':[60,100]}]}];m=M.read(**d)['traces'][0]['metadata'];self.assertEqual((m['aircraftTypes'],m['aircraftBasis']),(['powered-aircraft'],'trace'))
 def test_new_reader_epoch_stays_readable_for_review(self):
  import vac_auto as A
  self.assertIn(A.CIRCUIT_READING,L.CIRCUIT_READABLE);self.assertNotIn(A.CIRCUIT_READING,L.CIRCUIT_VALIDATED)
 def test_child_keeps_closed_basis_and_legacy_parent_input_still_reads(self):
  for basis in ('trace','heading','none'):
   f=self.model();f['metadata']['aircraftBasis']=basis;meta=C.meta_of(f);self.assertEqual(meta['aircraftBasis'],basis);self.assertTrue(L.check_meta(meta));legacy=dict(meta);legacy.pop('aircraftBasis');self.assertTrue(L.check_meta(legacy))
  for bad in (None,True,{},'HELIPORT','available'):
   f=self.model();meta=C.meta_of(f);meta['aircraftBasis']=bad;self.assertFalse(L.check_meta(meta))
 def test_same_input_repeats_without_io_or_mutation(self):
  from unittest.mock import patch
  import builtins,io
  data=inputs([line('L0',[20,100],[180,100])],[word('HELIPORT',[10,10,90,20])],kind='VACH');saved=copy.deepcopy(data);expected=M.read(**data)
  with patch.object(builtins,'open',side_effect=AssertionError('IO')),patch.object(io,'open',side_effect=AssertionError('IO')):self.assertEqual(M.read(**data),expected)
  self.assertEqual(data,saved)
if __name__=='__main__':unittest.main()
