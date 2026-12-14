"""Invented maximum label/arrow workload; every irrelevant label is charged."""
import copy,pathlib,sys,unittest
from unittest.mock import patch
sys.path[:0]=[str(pathlib.Path(__file__).resolve().parents[1]/'tools/report-vfr'),str(pathlib.Path(__file__).parent)]
import vac_trace_geometry as T
from test_vac_auto_circuits import fixture

def source(labels=T.MAX_LABELS,arrows=T.MAX_ARROWS):
 v=fixture();dart=v['objects'][0];objects=[o for o in v['objects'] if not o.get('fill')]
 objects += [dict(copy.deepcopy(dart),ref='C'+str(1000+i)) for i in range(arrows)]
 records=[{'text':'13','x':121,'y':98} for _ in range(256)]
 records += [{'text':'invented irrelevant words','x':400,'y':400} for _ in range(labels-256)]
 return objects,records

def read(objects,labels):return T.read(objects,labels,'VISUAL LANDING',sha256='a'*64,page=1,size=[500,600],kind='VAC')

class HeadingWork(unittest.TestCase):
 def test_all_4096_labels_and_64_arrows_have_bounded_accounted_work(self):
  objects,labels=source();r=read(objects,labels);self.assertEqual(len(r['arrows']),T.MAX_ARROWS);self.assertLessEqual(r['stats']['checks'],T.MAX_CHECKS);self.assertTrue(all(not a['runways'] for a in r['arrows']))
  base=read(objects,labels[:256]);self.assertEqual(r['arrows'],base['arrows']);self.assertEqual(r['stats']['checks']-base['stats']['checks'],T.MAX_LABELS-256)
 def test_exact_work_limit_then_one_less_refuses(self):
  objects,labels=source();r=read(objects,labels);n=r['stats']['checks']
  with patch.object(T,'MAX_CHECKS',n):self.assertEqual(read(objects,labels),r)
  with patch.object(T,'MAX_CHECKS',n-1),self.assertRaisesRegex(ValueError,'comparison'):read(objects,labels)
 def test_one_more_source_label_or_arrow_refuses(self):
  objects,labels=source()
  with self.assertRaises(ValueError):read(objects,labels+[labels[-1]])
  with self.assertRaises(ValueError):read(objects+[dict(copy.deepcopy(objects[-1]),ref='C99999')],labels)
 def test_irrelevant_label_order_cannot_change_arrow_associations(self):
  objects,labels=source();a=read(objects,labels);b=read(objects,list(reversed(labels)));self.assertEqual(a['arrows'],b['arrows']);self.assertEqual(a['stats']['checks'],b['stats']['checks'])

if __name__=='__main__':unittest.main()
