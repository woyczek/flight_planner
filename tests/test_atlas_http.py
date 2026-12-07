"""Read-only loopback navigation from another tool; no browser or renderer."""
import pathlib,sys,tempfile,threading,unittest,urllib.request,urllib.error
from http.server import ThreadingHTTPServer
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'tools'))
from source_atlas import Atlas,handler
class Http(unittest.TestCase):
 def test_other_tool_can_navigate_but_cannot_embed_or_fetch_the_registry(self):
  with tempfile.TemporaryDirectory() as root:
   a=Atlas({'invented':root});server=ThreadingHTTPServer(('127.0.0.1',0),handler(a));worker=threading.Thread(target=server.serve_forever,daemon=True);worker.start();base='http://127.0.0.1:'+str(server.server_port)
   def status(path,headers):
    try:
     with urllib.request.urlopen(urllib.request.Request(base+path,headers=headers),timeout=5) as r:r.read();return r.status
    except urllib.error.HTTPError as e:e.close();return e.code
   try:
    navigation={'Sec-Fetch-Site':'same-site','Sec-Fetch-Mode':'navigate','Sec-Fetch-Dest':'document','Sec-Fetch-User':'?1'}
    self.assertEqual(status('/?document='+'a'*64+'&page=3',navigation),200);self.assertEqual(status('/catalogue.json',navigation),403);self.assertEqual(status('/',{**navigation,'Sec-Fetch-Dest':'iframe'}),403);self.assertEqual(status('/original/'+'f'*64,{}),404)
   finally:server.shutdown();server.server_close();worker.join(timeout=5)
if __name__=='__main__':unittest.main()
