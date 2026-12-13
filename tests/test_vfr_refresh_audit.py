"""Invented refresh products: the audit never rewrites the family it reads."""
import contextlib,copy,io,json,pathlib,sys,tempfile,unittest
from types import SimpleNamespace
from unittest.mock import patch
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'tools/report-vfr'))
import refresh_vfr as R

class RefreshAudit(unittest.TestCase):
 def setup_files(self,root):
  out=root/'data';out.mkdir();old={'aerodromes':[{'icao':'ZZZZ','fingerprint':'old'}]};product=out/'vfr-compiled.json';product.write_text(json.dumps(old),encoding='utf-8');config=root/'config.json';config.write_text(json.dumps({'sourceDirectory':'sources','outputDirectory':'data','interpretationsDirectory':'reviews','sourceAirac':'2030-06-06','calculationAirac':'2030-06-06'}),encoding='utf-8');new={'generatedAt':None,'calculationAirac':'2030-06-06','sourceAirac':'2030-06-06','summary':{},'errors':[],'aerodromes':[{'icao':'ZZZZ','fingerprint':'new','status':'check'}]};return config,product,new
 def test_success_writes_only_separate_audit_report_and_no_cache(self):
  with tempfile.TemporaryDirectory() as name:
   root=pathlib.Path(name);config,product,new=self.setup_files(root);before=product.read_bytes()
   with patch.object(R,'compile_corpus',return_value=new) as compile,contextlib.redirect_stdout(io.StringIO()):result=R.run(config)
   self.assertEqual(product.read_bytes(),before);self.assertEqual(result['sourceChanged'],['ZZZZ']);self.assertIsNone(compile.call_args.args[1]);self.assertEqual(compile.call_args.kwargs['calculation_airac'],'2030-06-06');self.assertEqual(sorted(p.relative_to(product.parent).as_posix() for p in product.parent.rglob('*') if p.is_file()),['local/vfr-refresh/refresh-report.json','vfr-compiled.json'])
 def test_missing_aerodrome_or_compilation_error_keeps_product(self):
  for error in (False,True):
   with tempfile.TemporaryDirectory() as name:
    config,product,new=self.setup_files(pathlib.Path(name));before=product.read_bytes();new['aerodromes']=[]
    if error:new['errors']=[{'icao':'ZZZZ','reason':'invented unread source'}]
    with patch.object(R,'compile_corpus',return_value=new),self.assertRaises(RuntimeError):R.run(config)
    self.assertEqual(product.read_bytes(),before);self.assertFalse((product.parent/'history').exists())
 def test_report_override_cannot_overwrite_product_family(self):
  with tempfile.TemporaryDirectory() as name:
   config,product,new=self.setup_files(pathlib.Path(name));d=json.loads(config.read_text());d['reportDirectory']='data';config.write_text(json.dumps(d))
   with patch.object(R,'compile_corpus') as compile,self.assertRaises(ValueError):R.run(config)
   compile.assert_not_called();self.assertFalse((product.parent/'local').exists())
 def test_invented_windows_junction_is_refused_before_any_mkdir(self):
  with tempfile.TemporaryDirectory() as name:
   root=pathlib.Path(name);config,product,new=self.setup_files(root);target=product.parent/'local'
   original=pathlib.Path.lstat
   def invented(p,*args,**kwargs):return SimpleNamespace(st_mode=0,st_file_attributes=0x400) if p==target else original(p,*args,**kwargs)
   with patch.object(pathlib.Path,'lstat',invented),patch.object(R,'compile_corpus') as compile,self.assertRaises(ValueError):R.run(config)
   compile.assert_not_called();self.assertFalse(target.exists())

if __name__=='__main__':unittest.main()
