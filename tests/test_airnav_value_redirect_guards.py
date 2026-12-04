"""Invented coordinate-value attacks and real shared redirect policy, no network."""
import io,json,sys,tempfile,time,unittest,urllib.request,urllib.error,urllib.response
from email.message import Message
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import airnav_eaip as A
import outbound

def response(url,body,code=200,location=None):
    headers=Message()
    if location:headers['Location']=location
    value=urllib.response.addinfourl(io.BytesIO(body),headers,url,code);value.msg='OK' if code==200 else 'Found';return value

class ValueAndRedirectGuards(unittest.TestCase):
    def test_exact_64_coordinate_characters_then_65(self):
        def page(lat,lon):return '<tr id="SP-ZENAA"><td id="SP-ZENAA-LAT">'+lat+'</td><td id="SP-ZENAA-LONG">'+lon+'</td></tr>'
        lat='550000N'+' '*57;lon='0100000E'+' '*56;self.assertEqual(A.parse_enr44(page(lat,lon)),[{'id':'ZENAA','lat':55.0,'lon':10.0,'remarks':''}])
        self.assertEqual(A.parse_enr44(page(lat+' ',lon)),[]);self.assertEqual(A.parse_enr44(page(lat,lon+' ')),[])
    def test_eight_63000_character_coordinate_values_finish_under_one_second(self):
        for field in ('LAT','LONG'):
            token='id="SP-ZENAA-'+field+'">';body=(token*4000)[:63000];page=('<tr id="SP-ZENAA">'+body+'</tr>')*8;start=time.monotonic();self.assertEqual(A.parse_enr44(page),[]);self.assertLess(time.monotonic()-start,1)
    def run_capture(self,destination):
        calls=[];real_opener=outbound.opener
        class FixtureHttps(urllib.request.HTTPSHandler):
            def https_open(self,request):
                url=request.full_url;calls.append(url)
                if url==A.AIM:return response(url,b'',302,destination)
                return response(url,('invented '+url).encode())
        def opener(*handlers,**kwargs):return real_opener(FixtureHttps(),*handlers,**kwargs)
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)
            with patch.object(A,'DEV_CACHE',str(root/'cache')),patch.object(A,'current_issue',return_value=(A.HOST+'/AIRAC/2030-01-03-AIRAC/html/index.html','2030-01-03')),patch.object(A,'convert',return_value=({},0,0)),patch('outbound.opener',side_effect=opener),patch('outbound.log'),patch('builtins.print'):
                if destination.startswith('https://www.airnav.ie/'):
                    A.main([str(root/'out')]);records=[json.loads(p.read_text(encoding='utf-8'))['files'][0] for p in (root/'cache').glob('*.manifest.json')];entry=next(r for r in records if r['requestedUrl']==A.AIM);self.assertEqual(entry['url'],destination);self.assertEqual(len(calls),5)
                else:
                    with self.assertRaises(urllib.error.HTTPError):A.main([str(root/'out')])
                    self.assertEqual(calls,[A.AIM]);self.assertEqual(list((root/'cache').glob('*.manifest.json')),[])
    def test_cross_host_redirect_is_refused_before_second_request(self):
        self.run_capture('https://elsewhere.invalid/capture')
    def test_https_downgrade_is_refused(self):
        self.run_capture('http://www.airnav.ie/capture')
    def test_same_host_redirect_keeps_final_and_requested_addresses(self):
        self.run_capture(A.HOST+'/invented-retained-index.html')
if __name__=='__main__':unittest.main()
