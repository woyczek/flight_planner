"""Source-only automatic/reviewed APIs on complete invented original PDFs."""
import copy,json,pathlib,sys,tempfile,unittest
sys.path[:0]=[str(pathlib.Path(__file__).resolve().parents[1]/'tools/report-vfr'),str(pathlib.Path(__file__).parent)]
import vac_auto as A,vac_parser as P
from vac_reviewed import read as reviewed
from test_vac_auto_circuits import invented_pdf
from test_vac_complex_traces import stroke,complex_path
from test_vac_arrow_path_turns import dart
CAL={'longitude':[0,0,360,3.6],'latitude':[0,3,300,0]}

def setup(root,objects,kind='VAC',feature_kind='circuit'):
 path=root/'original.pdf';path.write_bytes(invented_pdf({'size':[360,300],'labels':[],'objects':objects,'extraLines':['AIRAC 2026-11-26']}));sha=P.sha(path);entry={'icao':'ZZZZ','sources':{kind:{'file':str(path),'sha256':sha}}};seeds={'aerodromes':{'ZZZZ':{kind:{'sourceSha256':sha,'calibrations':{'1':CAL},'features':[{'key':'invented','kind':feature_kind,'pdfPage':1,'vectorRefs':['C0']}]}}}}
 return entry,seeds

class ReaderContract(unittest.TestCase):
 def test_automatic_entry_has_metadata_and_no_drawable_features(self):
  with tempfile.TemporaryDirectory() as name:
   entry,_=setup(pathlib.Path(name),[stroke('C0',[['m',[50,50]],['c',[105,50],[150,95],[150,150]]]),dart('C1',[150,140],[0,1])]);a=A.automatic_seed(entry)
   self.assertEqual(len(a['vac']['entryIndications']),1);self.assertEqual(a['sources']['VAC']['pages'][0]['features'],[]);self.assertEqual(a['vac']['entryIndications'][0]['source']['cycle'],'2026-11-26')
 def test_reviewed_entry_vector_never_becomes_a_drawn_curve(self):
  with tempfile.TemporaryDirectory() as name:
   entry,seeds=setup(pathlib.Path(name),[stroke('C0',[['m',[50,50]],['c',[105,50],[150,95],[150,150]]]),dart('C1',[150,140],[0,1])]);a=reviewed(entry,seeds)
   self.assertEqual(a['vac']['charts']['VAC']['pages'][0]['features'],[]);self.assertEqual(len(a['vac']['entryIndications']),1)
 def test_explicit_reviewed_entry_selection_is_metadata_without_geometry(self):
  with tempfile.TemporaryDirectory() as name:
   entry,seeds=setup(pathlib.Path(name),[stroke('C0',[['m',[50,50]],['c',[65,65],[85,85],[100,100]]])],feature_kind='entry');a=reviewed(entry,seeds)
   self.assertEqual(a['vac']['charts']['VAC']['pages'][0]['features'],[]);self.assertFalse(a['vac']['entryIndications'][0]['drawable'])
 def test_reviewed_closed_track_has_15_total_points_and_stamp(self):
  with tempfile.TemporaryDirectory() as name:
   entry,seeds=setup(pathlib.Path(name),[stroke('C0',complex_path())]);a=reviewed(entry,seeds);f=a['vac']['charts']['VAC']['pages'][0]['features'][0]
   self.assertLessEqual(sum(len(s['vertices']) for s in f['segments']),15);self.assertEqual(f['sha256'],entry['sources']['VAC']['sha256']);self.assertEqual(a['readerStamp']['reader']['version'],P.VERSION);self.assertEqual(a['vac']['traceModels']['VAC'][0]['cycle'],'2026-11-26')
 def test_nonempty_readings_identical_with_and_without_previous_product_or_base(self):
  with tempfile.TemporaryDirectory() as name:
   root=pathlib.Path(name);entry,seeds=setup(root,[stroke('C0',complex_path())]);readers=[lambda:A.automatic_seed(entry),lambda:A.extract_automatic(entry),lambda:reviewed(entry,seeds)];before=[json.dumps(f(),sort_keys=True,ensure_ascii=False) for f in readers]
   for path in ('data/sia/vac/ZZZZ.json','data/sia/base/aerodromes.json','data/proc/2026-11-26/ZZZZ.json'):
    p=root/path;p.parent.mkdir(parents=True,exist_ok=True);p.write_text('{broken previous product',encoding='utf-8')
   after=[json.dumps(f(),sort_keys=True,ensure_ascii=False) for f in readers];self.assertEqual(before,after);self.assertEqual(after,[json.dumps(f(),sort_keys=True,ensure_ascii=False) for f in readers])


 def test_reviewed_entry_subpath_does_not_erase_another_drawn_subpath(self):
  from vac_reviewed import refine_feature
  feature={'key':'invented','segments':[{'id':'C0:0','vertices':[P.make_vertex('a',[10,10],CAL,'pdf_vector'),P.make_vertex('b',[20,20],CAL,'pdf_vector')]},{'id':'C0:1','vertices':[P.make_vertex('c',[100,100],CAL,'pdf_vector'),P.make_vertex('d',[200,100],CAL,'pdf_vector')]}]}
  model={'sha256':'a'*64,'entryIndications':[{'source':{'fragments':['C0:0']}}],'traces':[]}
  f=refine_feature(feature,{'vectorRefs':['C0'],'kind':'circuit'},model,CAL,'ZZZZ','VAC',1)
  self.assertEqual(len(f['segments']),1);self.assertEqual(f['segments'][0]['id'],'C0:1')

 def test_review_selection_exact_250_features_and_next_refused(self):
  from vac_reviewed import bounded_selection
  selection={'aerodromes':{'ZZZZ':{'VAC':{'features':[{'vectorRefs':[]} for _ in range(250)],'calibrations':{}}}}};self.assertEqual(len(bounded_selection(selection,'ZZZZ')['aerodromes']['ZZZZ']['VAC']['features']),250);selection['aerodromes']['ZZZZ']['VAC']['features'].append({'vectorRefs':[]})
  with self.assertRaises(ValueError):bounded_selection(selection,'ZZZZ')
 def test_review_selection_exact_512_refs_and_next_refused(self):
  from vac_reviewed import bounded_selection
  selection={'aerodromes':{'ZZZZ':{'VAC':{'features':[{'vectorRefs':['C'+str(i) for i in range(512)]}],'calibrations':{}}}}};self.assertTrue(bounded_selection(selection,'ZZZZ'));selection['aerodromes']['ZZZZ']['VAC']['features'][0]['vectorRefs'].append('C512')
  with self.assertRaises(ValueError):bounded_selection(selection,'ZZZZ')
 def test_absent_selected_vector_is_a_clear_refusal(self):
  with tempfile.TemporaryDirectory() as name:
   entry,seeds=setup(pathlib.Path(name),[stroke('C0',complex_path())]);seeds['aerodromes']['ZZZZ']['VAC']['features'][0]['vectorRefs']=['C999']
   with self.assertRaisesRegex(ValueError,'absent from source'):reviewed(entry,seeds)

 def test_invalid_calibration_is_refused_before_any_projection(self):
  from vac_reviewed import bounded_selection
  for value in (float('nan'),10**400):
   cal=copy.deepcopy(CAL);cal['longitude'][1]=value;selection={'aerodromes':{'ZZZZ':{'VAC':{'features':[],'calibrations':{'1':cal}}}}}
   with self.assertRaises(ValueError):bounded_selection(selection,'ZZZZ')
  cal=copy.deepcopy(CAL);cal['latitude'][2]=cal['latitude'][0];selection={'aerodromes':{'ZZZZ':{'VAC':{'features':[],'calibrations':{'1':cal}}}}}
  with self.assertRaises(ValueError):bounded_selection(selection,'ZZZZ')
 def test_absent_selected_page_is_a_clear_refusal(self):
  with tempfile.TemporaryDirectory() as name:
   entry,seeds=setup(pathlib.Path(name),[stroke('C0',complex_path())]);seed=seeds['aerodromes']['ZZZZ']['VAC'];seed['calibrations']={'2':CAL}
   with self.assertRaisesRegex(ValueError,'page absent from source'):reviewed(entry,seeds)

 def test_disconnected_budget_refusal_retains_source_selection_without_a_prefix(self):
  from vac_reviewed import refine_feature
  feature={'key':'invented','segments':[{'id':'L'+str(i)+':0','vertices':[P.make_vertex('a'+str(i),[10,i*10],CAL,'pdf_vector'),P.make_vertex('b'+str(i),[20,i*10],CAL,'pdf_vector')]} for i in range(8)]};refs=['L'+str(i) for i in range(8)];model={'sha256':'a'*64,'entryIndications':[],'traces':[]}
  f=refine_feature(feature,{'vectorRefs':refs,'kind':'circuit'},model,CAL,'ZZZZ','VAC',1);self.assertFalse(f['drawable']);self.assertEqual(f['segments'],[]);self.assertEqual(f['sourceSelection']['vectorRefs'],refs);self.assertEqual(f['sha256'],'a'*64);self.assertIn('characteristic-disconnected-budget',f['unread'])

if __name__=='__main__':unittest.main()
