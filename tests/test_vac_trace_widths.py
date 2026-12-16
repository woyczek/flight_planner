"""Invented trace-width boundaries shared by automatic VAC source readers."""
import copy,json,pathlib,sys,types,unittest
sys.path[:0]=[str(pathlib.Path(__file__).resolve().parents[1]/'tools/report-vfr'),str(pathlib.Path(__file__).parent)]
import vac_trace_geometry as T,vac_auto as V,vac_drawing_conventions as C
from test_vac_complex_traces import stroke,read
from test_vac_drawing_conventions import inputs

def native(width):
 o=stroke('L0',[['m',[50,100]],['l',[100,100]]]);o.update(linewidth=width,pts=[[50,100],[100,100]],x0=50,x1=100,top=100,bottom=100,width=50,height=0,dash=([6,3],0));return o

class Widths(unittest.TestCase):
 def test_exact_width_edges_and_outside(self):
  for w,n in ((1.28,1),(1.294,1),(1.52,1),(1.279999,0),(1.520001,0),(.5,0)):
   o=native(w);self.assertEqual(len(read([o],styles='published')['fragments']),n)
 def test_automatic_features_use_same_width_and_keep_native_positions(self):
  for w,n in ((1.28,1),(1.294,1),(1.52,1),(1.279999,0),(1.520001,0)):
   p=types.SimpleNamespace(curves=[],lines=[native(w)]);cal={'longitude':[0,30,300,30.1],'latitude':[0,23.1,300,23],'mapBoundsPdf':[0,0,300,300]};f=V.automatic_features(p,cal,'ZZZZ','VAC',1);self.assertEqual(len(f),n)
   if f:self.assertEqual([x['pdfXY'] for x in f[0]['segments'][0]['vertices']],[[50,100],[100,100]])
 def test_solid_and_dashed_original_ink_survive_without_a_default_category(self):
  for dash in ([],[6,3]):
   o=native(1.294);o['dash']=(dash,0);r=read([o],styles='published');f=r['fragments'][0];self.assertEqual(f['strokePattern']['array'],dash);self.assertEqual(f['strokeWidthPt'],1.294);self.assertEqual(f['usage'],'unclassified');self.assertEqual(f['commands'],o['path'])
 def test_convention_needs_selection_and_only_its_closed_style(self):
  roles,circuits=inputs(width=1.294);self.assertEqual(C.read(roles,circuits)['rows'],[]);self.assertEqual(C.read(roles,circuits,convention=C.CONVENTION)['rows'][0]['family'],'glider')
  roles['rows'][0]['source']['path']['strokeWidthPt']=1.279999;self.assertEqual(C.read(roles,circuits,convention=C.CONVENTION)['rows'],[])
 def test_width_extension_does_not_close_a_native_gap(self):
  a=native(1.294);b=native(1.294);b.update(ref='L1',path=[['m',[110,100]],['l',[180,100]]]);r=read([a,b],styles='published');self.assertEqual(len(r['fragments']),2);self.assertEqual(r['fragments'][0]['pdfXY'][-1],[100,100]);self.assertEqual(r['fragments'][1]['pdfXY'][0],[110,100]);self.assertEqual(len(r['components']),2)
 def test_repeat_is_identical_and_does_not_change_supplied_source(self):
  o=native(1.294);saved=copy.deepcopy(o);self.assertEqual(json.dumps(read([o],styles='published'),sort_keys=True),json.dumps(read([o],styles='published'),sort_keys=True));self.assertEqual(o,saved)

if __name__=='__main__':unittest.main()
