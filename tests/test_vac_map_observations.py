"""Invented all-ink observations preserve labels without inventing their roles."""
import copy,json,pathlib,sys,tempfile,unittest
from unittest.mock import patch
sys.path[:0]=[str(pathlib.Path(__file__).resolve().parents[1]/'tools/report-vfr'),str(pathlib.Path(__file__).parent)]
import vac_map_observations as M,vac_trace_geometry as T
from test_vac_complex_traces import stroke
SHA='b'*64

def scene():
 objects=[]
 for i,color in enumerate(([0,0,0],[0,.8,0],[.7,0,.7])):
  obj=stroke('L'+str(i),[['m',[20,50+i*40]],['l',[100,50+i*40]]]);obj.update(stroking_color=color,dash=([],0));objects.append(obj)
 return objects,[{'text':'NX','x':50,'y':20},{'text':'INVENTED LANDMARK','x':150,'y':150},{'text':'HEL DEP','x':180,'y':180}]

def read(objects=None,labels=None,**kwargs):
 o,l=scene();return M.read(o if objects is None else objects,l if labels is None else labels,'VISUAL LANDING',sha256=SHA,page=2,size=[300,300],kind='VAC',**kwargs)

class MapObservations(unittest.TestCase):
 def test_each_ink_retains_its_native_path_and_no_marker_role_or_coordinate(self):
  r=read();self.assertEqual(set(r),{'schema','sha256','page','frame','tracks','labels','requiresReview','complete','stats','unread'})
  for i,ink in enumerate(('black','green','purple')):
   f=r['tracks'][ink]['fragments'];self.assertEqual([x['objectRef'] for x in f],['L'+str(i)]);self.assertEqual(f[0]['commands'],scene()[0][i]['path']);self.assertFalse(f[0]['closed']);self.assertEqual(f[0]['usage'],'unclassified')
  self.assertEqual([x['role'] for x in r['labels']],['unknown']*3);self.assertTrue(all(set(x)=={'text','pdfXY','role'} for x in r['labels']));self.assertFalse(r['complete']);self.assertIn('marker-role-unread',r['unread'])
 def test_missing_ink_or_label_never_becomes_an_absence_certificate(self):
  o,l=scene();r=read(o[:2],[]);self.assertEqual(r['tracks']['purple']['fragments'],[]);self.assertEqual(r['labels'],[]);self.assertFalse(r['complete']);self.assertTrue(r['requiresReview'])
 def test_map_bound_selects_positions_without_moving_or_clipping(self):
  r=read(bounds=[0,0,100,100]);self.assertEqual(r['labels'],[{'text':'NX','pdfXY':[50,20],'role':'unknown'}]);self.assertEqual(r['tracks']['black']['fragments'][0]['pdfXY'],[[20,50],[100,50]])
 def test_exact_label_and_output_bounds_then_beyond(self):
  labels=[{'text':'NX','x':50,'y':20}]*4096;r=read([],labels);self.assertEqual(len(r['labels']),4096)
  with self.assertRaises(ValueError):read([],labels+[labels[0]])
  r=read();n=len(json.dumps(r,ensure_ascii=False,allow_nan=False,separators=(',',':')))
  with patch.object(M,'MAX_OUTPUT',n):self.assertEqual(read(),r)
  with patch.object(M,'MAX_OUTPUT',n-1),self.assertRaises(ValueError):read()
 def test_source_data_not_mutated_order_deterministic_no_io_or_base_feedback(self):
  import builtins
  o,l=scene();saved=copy.deepcopy((o,l));expected=json.dumps(read(o,l),sort_keys=True)
  self.assertEqual(json.dumps(read(list(reversed(o)),list(reversed(l))),sort_keys=True),expected);self.assertEqual((o,l),saved)
  with tempfile.TemporaryDirectory() as d:
   for prior in (False,True):
    if prior:
     for name in ('previous.json','aerodromes.json'):(pathlib.Path(d)/name).write_text('{}')
    with patch.object(builtins,'open',side_effect=AssertionError('unexpected IO')):self.assertEqual(json.dumps(read(o,l),sort_keys=True),expected)
 def test_wrong_ink_and_damaged_positions_refuse(self):
  o,l=scene();l[0]['x']=float('nan')
  with self.assertRaises(ValueError):read(o,l)
  with self.assertRaises(ValueError):T.read([],[],'VISUAL LANDING',sha256=SHA,page=1,size=[300,300],kind='VAC',ink='invented')

if __name__=='__main__':unittest.main()
