"""Invented atlas records: source originals and generated facts stay distinct."""
import hashlib,json,pathlib,sys,tempfile,unittest
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'tools'))
from source_atlas import Atlas,private_output

class AtlasDelivery(unittest.TestCase):
 def test_generated_geojson_has_own_identity_without_becoming_a_source_original(self):
  with tempfile.TemporaryDirectory() as root:
   p=pathlib.Path(root);raw=b'%PDF-invented source';sha=hashlib.sha256(raw).hexdigest();(p/'ZZ_ENR_3_2.pdf').write_bytes(raw);f=p/'reader.geojson';f.write_text(json.dumps({'pdfSha256':sha,'features':[{'properties':{'sog':'airway','page':3}}]}),encoding='utf-8')
   atlas=Atlas({'invented':root}).build();data=hashlib.sha256(f.read_bytes()).hexdigest()
   self.assertEqual(set(atlas.originals),{sha});self.assertEqual(set(atlas.data),{data});self.assertEqual(atlas.enriched(data)['sources'],[{'sha256':sha}]);self.assertNotIn(data,atlas.originals)
 def test_export_and_http_enriched_data_use_the_supported_json_ceiling(self):
  import threading,urllib.request
  from http.server import ThreadingHTTPServer
  from source_atlas import handler
  with tempfile.TemporaryDirectory() as root:
   p=pathlib.Path(root);raw=b'%PDF-invented source';sha=hashlib.sha256(raw).hexdigest();(p/'ZZ_ENR_3_2.pdf').write_bytes(raw);(p/'reader.json').write_text(json.dumps({'pdfSha256':sha,'features':[]}),encoding='utf-8')
   atlas=Atlas({'invented':root}).build();key=next(iter(atlas.data));self.assertEqual(atlas.export(p/'out','http://127.0.0.1:8800'),1);saved=json.loads((p/'out/linked-json'/(key+'.json')).read_text(encoding='utf-8'));self.assertEqual(saved['sources'],[{'sha256':sha}])
   server=ThreadingHTTPServer(('127.0.0.1',0),handler(atlas));worker=threading.Thread(target=server.serve_forever,daemon=True);worker.start()
   try:
    with urllib.request.urlopen('http://127.0.0.1:'+str(server.server_port)+'/data/'+key,timeout=5) as response:
     self.assertEqual(response.status,200);self.assertEqual(json.load(response)['sources'],[{'sha256':sha}])
   finally:server.shutdown();server.server_close();worker.join(timeout=5)
 def test_explicit_downloaded_json_keeps_its_raw_source_identity(self):
  with tempfile.TemporaryDirectory() as root:
   p=pathlib.Path(root);raw=b'{"features":[],"invented":true}';sha=hashlib.sha256(raw).hexdigest();(p/'raw.json').write_bytes(raw);(p/'acquisition-manifest.json').write_text(json.dumps({'files':[{'file':'raw.json','sha256':sha,'url':'https://publisher.invalid/raw.json'}]}),encoding='utf-8')
   atlas=Atlas({'invented':root}).build();self.assertEqual(set(atlas.originals),{sha});self.assertEqual(atlas.file(sha)[0],raw)
 def test_wrong_original_hash_does_not_promote_generated_json(self):
  with tempfile.TemporaryDirectory() as root:
   p=pathlib.Path(root);(p/'reader.json').write_text('{"features":[]}',encoding='utf-8');(p/'acquisition-manifest.json').write_text(json.dumps({'files':[{'file':'reader.json','sha256':'0'*64,'url':'https://publisher.invalid/original.json'}]}),encoding='utf-8')
   self.assertEqual(Atlas({'invented':root}).build().originals,{})
 def test_standalone_private_output_outside_repository_is_allowed(self):
  with tempfile.TemporaryDirectory() as root:
   out=pathlib.Path(root)/'private/out';self.assertEqual(private_output(out),out.resolve());self.assertFalse(out.exists())
 def test_repository_output_stays_under_local_and_refuses_before_mkdir(self):
  with tempfile.TemporaryDirectory() as root:
   p=pathlib.Path(root);(p/'.git').mkdir();refused=p/'tools/generated'
   with self.assertRaisesRegex(ValueError,'private'):private_output(refused)
   self.assertFalse(refused.parent.exists());self.assertEqual(private_output(p/'data/local/atlas'),(p/'data/local/atlas').resolve())
 def test_linked_output_is_refused_before_any_file_is_written(self):
  with tempfile.TemporaryDirectory() as root,tempfile.TemporaryDirectory() as outside:
   p=pathlib.Path(root)/'linked'
   try:p.symlink_to(outside,target_is_directory=True)
   except OSError:
    try:
     import _winapi
     _winapi.CreateJunction(outside,str(p))
    except (ImportError,AttributeError,OSError):self.skipTest('link creation unavailable')
   with self.assertRaisesRegex(ValueError,'linked'):private_output(p/'new')
   self.assertEqual(list(pathlib.Path(outside).iterdir()),[])

if __name__=='__main__':unittest.main()
