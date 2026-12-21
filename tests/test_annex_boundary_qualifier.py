"""Invented unparenthesized boundary qualifiers in shared Annex cells."""
import pathlib,sys,unittest
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'tools'))
from aip.readers import annex_package as R
from aip.scoped_annex import point
from test_annex_grouped_reuse import source

class BoundaryQualifier(unittest.TestCase):
 def test_position_id_and_qualifier_in_both_source_forms(self):
  for name in ('ZALPA FIR BDRY','ZALPA (FIR BDRY)'):
   p=point(name+' 390000N 0800000E',[30,60,60,95]);self.assertEqual((p['id'],p['lat'],p['lon'],p['remarks']),('ZALPA',39.,80.,'FIR BDRY'))
 def test_no_unknown_qualifier_name_or_trailing_position_repair(self):
  for text in ['ZALPA FIR BDRY OTHER 390000N 0800000E','ZALPA SOMETHING BDRY 390000N 0800000E','ZALPA FIR BDRY 390000N 0800000E extra','ZALPA FIR BDRY 390000N 0800000E 400000N 0800000E','ZALPA ZBRAV FIR BDRY 390000N 0800000E','ZALPA FIR BDRY 399900N 0800000E']:
   self.assertIsNone(point(text,[30,60,60,95]),text)
 def test_complete_source_routes_still_require_their_own_distance(self):
  for flow in ('F','B','FB'):
   m,p=source(flow);before=R.read(m,p);m['routes']=[s.replace('ZALPA</td>','ZALPA FIR BDRY</td>') for s in m['routes']];after=R.read(m,p)
   self.assertEqual(len(after['segments']),4);self.assertEqual({s['dir'] for s in after['segments']},{flow});self.assertEqual([(s['route'],s['nm'],s['lower'],s['upper']) for s in after['segments']],[(s['route'],s['nm'],s['lower'],s['upper']) for s in before['segments']]);self.assertTrue(all({'id':'ZALPA','text':'FIR BDRY'} in s['groupedSource'].get('pointQualifiers',[]) for s in after['segments'] if s['a']['id']=='ZALPA'))
   m['routes']=[s.replace('1.0 NM','90.0 NM') for s in m['routes']];self.assertFalse(R.read(m,p)['segments'])
if __name__=='__main__':unittest.main()
