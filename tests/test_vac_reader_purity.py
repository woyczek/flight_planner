"""Invented source PDFs: independence from previously generated products."""
import copy,json,pathlib,sys,tempfile,unittest
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'tools/report-vfr'))
import vac_auto as A
import vac_parser as V
from test_vac_auto_circuits import fixture,invented_pdf

class ReviewedSourceOnly(unittest.TestCase):
 def test_previous_json_never_supplies_points_routes_or_notes(self):
  with tempfile.TemporaryDirectory() as root:
   root=pathlib.Path(root);p=root/'invented.pdf';p.write_bytes(invented_pdf(fixture()));digest=V.sha(p);entry={'icao':'ZZZZ','sources':{'VAC':{'file':str(p),'sha256':digest}}};seeds={'aerodromes':{'ZZZZ':{'VAC':{'sourceSha256':digest,'calibrations':{},'features':[]}}}};legacy=root/'legacy';legacy.mkdir();first=V.extract_one(entry,seeds,legacy);(legacy/'ZZZZ.json').write_text('{broken previous product',encoding='utf-8');second=V.extract_one(entry,seeds,legacy)
   first.pop('generatedAt');second.pop('generatedAt');self.assertEqual(first,second);self.assertEqual(second['points'],[])

if __name__=='__main__':unittest.main()
