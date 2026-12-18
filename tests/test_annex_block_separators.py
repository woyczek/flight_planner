"""Invented shared grammar cases; defaults and every country stay independent."""
import copy,pathlib,sys,unittest
sys.path[:0]=[str(pathlib.Path(__file__).resolve().parents[1]/'tools'),str(pathlib.Path(__file__).parent)]
from aip.readers import annex_package as R
from aip.common import Refusal
from test_annex_package_variants import source
GLOBAL='Published geographical coordinates indicating latitude and longitude are expressed in terms of the World Geodetic System — 1984 (WGS-84).'

def invented():
 m,p=source();p['layout']['blockSeparators']=True
 m['datum']=m['datum'].replace('Datum: WGS84',GLOBAL)
 m['routes'][0]=m['routes'][0].replace('400000N 0450000E','<div>400000N</div><div>0450000E</div><div>ZZZ 090°</div>')
 return m,p

class AnnexBlocks(unittest.TestCase):
 def test_native_boundaries_keep_existing_result_contract(self):
  m,p=invented();r=R.read(m,p);self.assertEqual(len(r['segments']),2);self.assertEqual(set(r),{'points','segments','extra','stats'})
 def test_default_does_not_infer_a_missing_boundary(self):
  m,p=invented();p['layout'].pop('blockSeparators');self.assertEqual(len(R.read(m,p)['segments']),1)
 def test_unknown_switch_is_not_truthy(self):
  for v in ('yes',1,[],None):
   m,p=invented();p['layout']['blockSeparators']=v
   with self.assertRaises(Refusal):R.read(m,p)
 def test_reference_required_and_foreign_datum_still_refused(self):
  m,p=invented();m.pop('datum')
  with self.assertRaises(Refusal):R.read(m,p)
  m,p=invented();m['datum']+='<p>Datum: ED50</p>'
  with self.assertRaises(Refusal):R.read(m,p)
 def test_whole_global_statement_not_partial_ellipsoid_mention(self):
  for value in ('WGS-84','Ellipsoid is expressed in terms of the World Geodetic System — 1984 (WGS-84) ellipsoid.',GLOBAL.replace('latitude and longitude','latitude')):
   m,p=invented();m['datum']=m['datum'].replace(GLOBAL,value)
   with self.assertRaises(Refusal):R.read(m,p)
 def test_repeat_without_input_mutation(self):
  m,p=invented();before=copy.deepcopy((m,p));self.assertEqual(R.read(m,p),R.read(m,p));self.assertEqual((m,p),before)

if __name__=='__main__':unittest.main()
