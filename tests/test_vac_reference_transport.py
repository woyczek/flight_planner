"""Invented source point references through compact storage and launcher serving."""
import copy,json,pathlib,sys,tempfile,unittest
ROOT=pathlib.Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'tools'),str(ROOT/'tools/report-vfr'),str(ROOT/'tests')]
import pdf_vac_child as C,aero_chart_local as L,aero_traces as T,chart_reference_facts as R
SHA='a'*64

def reference(i=0,kind='VAC'):
 target=[2.5,49.5];source={'sha256':SHA,'page':3}
 return {'id':'point-reference-p3-'+str(i),'kind':'point-reference','chartKind':kind,'drawable':False,'target':{'id':'E2','publishedPosition':target},'source':source,'stem':{'startPdf':[20,30],'endPdf':[40,30]},'unread':['reference-georeferencing-review'],'link':{'status':'source-candidate','requiresReview':True,'datum':None,'positions':[[1.5,49],target],'source':source,'targetSources':[{'sha256':SHA,'page':7}]}}
def page(refs):return {'calibration':{},'features':[],'traceModel':{'pointReferences':refs}}
class Transport(unittest.TestCase):
 def test_vac_and_vach_reach_real_launcher_verb_shape(self):
  for kind in ('VAC','VACH'):
   p=page([reference(kind=kind)]);saved=copy.deepcopy(p);tracks=json.loads(C.tracks_of(p));self.assertTrue(L.check_tracks(tracks,SHA));self.assertEqual(p,saved)
   res=T._served(tracks,[100,100],{'media':[0,0,100,100],'rotate':0})
   self.assertEqual(res['state'],'ok');self.assertEqual(res['traces'][0]['reference']['position'],[2.5,49.5]);self.assertEqual(res['traces'][0]['reference']['sources'],[{'sha256':SHA,'page':7}]);self.assertEqual(len(res['traces'][0]['segments'][0]),2)
 def test_green_and_purple_reference_families_keep_their_source_role(self):
  from test_vac_cartographic_symbols import scene
  from test_vac_drawn_tracks import inputs
  import vac_drawn_tracks as D
  for ink,color,typ,phase in [('green',[0,.8,0],['helicopter'],None),('purple',[.7,0,.7],['all'],'departure')]:
   objects,words=scene()
   for o in objects:o.update(stroking_color=color,non_stroking_color=color)
   d=inputs(objects,words,kind='VACH',text='VISUAL APPROACH');d['native']=objects
   r=D.read(**d);self.assertEqual(len(r['pointReferences']),1);meta=r['pointReferences'][0]['metadata'];self.assertEqual(meta['aircraftTypes'],typ);self.assertEqual(meta['phase'],phase)
 def test_store_reload_source_binding_and_legacy_tracks(self):
  tracks=json.loads(C.tracks_of(page([reference()])))
  with tempfile.TemporaryDirectory() as d:
   self.assertTrue(L.write_tracks(d,SHA,[{'page':3,'size':[100,100]}],{3:tracks}));self.assertEqual(L.read_tracks(d,SHA)[3]['tracks'],tracks)
  self.assertTrue(L.check_tracks([tracks[0][:3]],SHA));self.assertFalse(L.check_tracks(tracks,'b'*64))
 def test_unresolved_or_conflicting_reference_never_drawn(self):
  for mutate in (lambda r:r.update(link=None),lambda r:r['unread'].append('source-axis-target-conflict'),lambda r:r['link'].update(targetSources=[])):
   r=reference();mutate(r);self.assertEqual(json.loads(C.tracks_of(page([r]))),[])
 def test_exact_64_references_and_one_more_refused(self):
  self.assertEqual(len(json.loads(C.tracks_of(page([reference(i) for i in range(64)])))),64)
  self.assertIsNone(C.tracks_of(page([reference(i) for i in range(65)])))
 def test_closed_limits_and_nonfinite_positions(self):
  v=R.compact_link(reference());self.assertTrue(R.check_link(v,SHA))
  for field,value in [('position',[181,0]),('position',[0,float('nan')]),('datum','WGS84'),('requiresReview',False),('target','../E2')]:
   bad=copy.deepcopy(v);bad[field]=value;self.assertFalse(R.check_link(bad,SHA))
  for n in (1,2000):
   v['sources'][0]['page']=n;self.assertTrue(R.check_link(v,SHA))
  v['sources'][0]['page']=2001;self.assertFalse(R.check_link(v,SHA))
 def test_combined_track_bound_exact_256_and_one_over(self):
  p=page([reference(i) for i in range(64)])
  f={'id':'ZZZZ:VAC:invented','segments':[{'vertices':[{'pdfXY':[10,20]},{'pdfXY':[20,30]}]}]}
  p['features']=[copy.deepcopy(f) for _ in range(192)];self.assertEqual(len(json.loads(C.tracks_of(p))),256)
  p['features'].append(copy.deepcopy(f));self.assertIsNone(C.tracks_of(p))
 def test_source_list_exact_32_then_one_more(self):
  r=reference();r['link']['targetSources']=[{'sha256':SHA,'page':i+1} for i in range(32)];self.assertEqual(len(R.compact_link(r)['sources']),32)
  r['link']['targetSources'].append({'sha256':SHA,'page':33});self.assertIsNone(R.compact_link(r))
if __name__=='__main__':unittest.main()
