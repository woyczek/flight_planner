"""Invented source PDFs: independence from previously generated products."""
import builtins,copy,json,pathlib,sys,tempfile,unittest
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'tools/report-vfr'))
from unittest.mock import patch
import vac_auto as A
import vac_parser as V
from test_vac_auto_circuits import fixture,invented_pdf

class ReviewedSourceOnly(unittest.TestCase):
 def test_previous_json_never_supplies_points_routes_or_notes(self):
  with tempfile.TemporaryDirectory() as root:
   root=pathlib.Path(root);p=root/'invented.pdf';p.write_bytes(invented_pdf(fixture()));digest=V.sha(p);entry={'icao':'ZZZZ','sources':{'VAC':{'file':str(p),'sha256':digest}}};seeds={'aerodromes':{'ZZZZ':{'VAC':{'sourceSha256':digest,'calibrations':{},'features':[]}}}};legacy=root/'legacy';legacy.mkdir();first=V.extract_one(entry,seeds,legacy);(legacy/'ZZZZ.json').write_text('{broken previous product',encoding='utf-8');second=V.extract_one(entry,seeds,legacy)
   first.pop('generatedAt');second.pop('generatedAt');self.assertEqual(first,second);self.assertEqual(second['points'],[])

def encoded(value):return json.dumps(value,ensure_ascii=False,allow_nan=False).encode('utf-8')

def source_setup(root):
 p=root/'source'/'invented.pdf';p.parent.mkdir();p.write_bytes(invented_pdf(fixture()));digest=V.sha(p);entry={'icao':'ZZZZ','sources':{'VAC':{'file':str(p),'sha256':digest}}};seeds={'aerodromes':{'ZZZZ':{'VAC':{'sourceSha256':digest,'calibrations':{},'features':[]}}}};return p,entry,seeds

class ByteIdenticalReadings(unittest.TestCase):
 def run_readers(self,root,entry,seeds):
  with patch.object(V,'stamp',side_effect=AssertionError('reader consulted the clock')):
   return [encoded(A.automatic_seed(entry)),encoded(A.extract_automatic(entry)),encoded(V.extract_one(entry,seeds,root/'data/sia/vfr'))]
 def test_two_replays_are_byte_identical(self):
  with tempfile.TemporaryDirectory() as name:
   root=pathlib.Path(name);p,entry,seeds=source_setup(root);self.assertEqual(self.run_readers(root,entry,seeds),self.run_readers(root,entry,seeds))
 def test_previous_product_present_or_absent_is_identical(self):
  with tempfile.TemporaryDirectory() as name:
   root=pathlib.Path(name);p,entry,seeds=source_setup(root);first=self.run_readers(root,entry,seeds)
   for folder in ('data/sia/vfr','data/sia/vac','data/sia/vac/base'):
    out=root/folder/'ZZZZ.json';out.parent.mkdir(parents=True,exist_ok=True);out.write_text('{"points":[{"id":"NEVER","lat":1,"lon":2}],"circuits":[{"hand":"MD"}]}',encoding='utf-8')
   self.assertEqual(first,self.run_readers(root,entry,seeds))
 def test_base_present_or_absent_is_identical_and_never_opened(self):
  with tempfile.TemporaryDirectory() as name:
   root=pathlib.Path(name);p,entry,seeds=source_setup(root);first=self.run_readers(root,entry,seeds)
   for filename in ('data/proc/2030-01-03/ZZZZ.json','data/sia/base/zz/2030-01-03/aerodromes.json','data/local/charts/ZZZZ.json'):
    path=root/filename;path.parent.mkdir(parents=True,exist_ok=True);path.write_text('{"runways":[{"id":"13","lat":12,"lon":34}]}',encoding='utf-8')
   seen=[];native_open=builtins.open;path_open=pathlib.Path.open
   def check(file):
    if isinstance(file,(str,pathlib.Path)):
     path=pathlib.Path(file).resolve();self.assertFalse(path.is_relative_to(root/'data'),str(path));seen.append(path)
   def opened(file,*args,**kwargs):check(file);return native_open(file,*args,**kwargs)
   def pathopened(file,*args,**kwargs):check(file);return path_open(file,*args,**kwargs)
   with patch('builtins.open',opened),patch.object(pathlib.Path,'open',pathopened):second=self.run_readers(root,entry,seeds)
   self.assertEqual(first,second);self.assertIn(p.resolve(),seen)

if __name__=='__main__':unittest.main()
