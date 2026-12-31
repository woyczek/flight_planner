"""Invented triangular targets and independently framed service inset."""
import copy,io,json,pathlib,sys,types,unittest
ROOT=pathlib.Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'tools'),str(ROOT/'tools/report-vfr'),str(ROOT/'tests')]
import vac_auto as A,vac_drawn_tracks as M,chart_reference_facts as R
from test_vac_cartographic_symbols import scene
from test_vac_drawn_tracks import inputs
from test_vac_complex_traces import stroke
from test_vac_auto_circuits import invented_pdf

def triangle(ref='C2',x=140,y=100):
 o=stroke(ref,[['m',[x-3,y+2]],['l',[x+3,y+2]],['l',[x,y-4]],['l',[x-3,y+2]],['h']]);o.update(linewidth=.5,fill=True,non_stroking_color=[1,1,1]);return o

def source():
 objects,_=scene();objects[0]['path'][0][1]=[10,100];objects[2]=triangle();return objects

def model(objects=None):
 objects=source()if objects is None else objects;v=inputs(objects,[],text='VISUAL APPROACH');v['native']=objects;return M.read(**v)

def panel():
 o={'x0':40,'top':100,'x1':210,'bottom':240,'path':[['m',[40,240]],['l',[210,240]],['l',[210,100]]],'linewidth':1.,'stroke':True,'stroking_color':[0,0,0]}
 c={'text':'HOSPITALS HELISTOPS SERVICE','x0':45,'x1':200,'top':215,'bottom':221}
 return types.SimpleNamespace(curves=[o],lines=[],chars=[c],rects=[])

class TriangleReferences(unittest.TestCase):
 def test_two_vertices_native_proof_and_unchanged_input(self):
  objects=source();old=copy.deepcopy(objects);v=model(objects);self.assertEqual(objects,old)
  self.assertEqual(v['pointReferenceExtensions'][0]['endPdf'],[140,100]);self.assertEqual(v['traces'][0]['pointsPdf'],[[10,100],[140,100]])
  self.assertEqual(len(v['traces'][0]['source']['symbolReferences'][0]['symbolPointsPdf']),10)
 def test_both_paint_orders_and_ink_families(self):
  for color in ([0,0,0],[0,.8,0],[.7,0,.7]):
   for reverse in (False,True):
    objects=source()
    for o in objects:o['stroking_color']=color
    if reverse:
     q=[x[1] for x in objects[0]['path']][::-1];objects[0]['path']=[['m',q[0]]]+[['l',p]for p in q[1:]]
    self.assertEqual(model(objects)['pointReferenceExtensions'][0]['endPdf'],[140,100])
 def test_missing_ambiguous_off_axis_filled_or_unknown_target_never_flies_teeth(self):
  for mode in ('missing','ambiguous','offaxis','filled','unknown-color'):
   objects=source()
   if mode=='missing':objects.pop()
   if mode=='ambiguous':objects.append(triangle('C3',142))
   if mode=='offaxis':objects[-1]=triangle(y=120)
   if mode=='filled':objects[-1]['non_stroking_color']=[0,0,0]
   if mode=='unknown-color':objects[-1]['stroking_color']=None
   v=model(objects);self.assertFalse(v.get('pointReferenceExtensions'));self.assertFalse(v['traces']);self.assertEqual(v['cartographicSymbols'][0]['role'],'point-reference-unresolved')
 def test_same_procedure_child_family_for_sid_star_iac(self):
  import pdfplumber
  from pypdf import PdfReader
  for kind in ('SID','STAR','IAC'):
   objects=source();objects[-1]['fill']=False
   b=invented_pdf({'size':[360,300],'objects':objects,'labels':[],'extraLines':[kind+' RWY 09']})
   with pdfplumber.open(io.BytesIO(b))as pdf:v=R.read(pdf.pages[0],PdfReader(io.BytesIO(b)).pages[0].get('/Resources',{}),sha256='a'*64,number=1)
   self.assertEqual(v['verdict'],'read');self.assertEqual(v['rows'][0]['endPdf'],[140,100]);self.assertIsNone(v['rows'][0]['target']);self.assertFalse(v['rows'][0]['drawable'])
 def test_compact_map_transport_has_no_teeth(self):
  import pdf_vac_child as C,aero_chart_local as L,aero_traces as T
  cal={'longitude':[0,10,500,15],'latitude':[0,30,500,25]};v=model();features=A.drawn_features(v,cal,'ZZZZ','VAC',2)
  tracks=json.loads(C.tracks_of({'calibration':cal,'features':features,'traceModel':v}));self.assertTrue(L.check_tracks(tracks,'a'*64));self.assertEqual(tracks[0][1],[[[10.,100.],[140.,100.]]]);self.assertEqual(T._served(tracks,[500,500],{'media':[0,0,500,500],'rotate':0})['state'],'ok')

 def test_triangle_budget_exact_and_one_more(self):
  from test_vac_cartographic_symbols import classify
  n=[triangle('C'+str(i))for i in range(256)];classify([],{},[],n)
  with self.assertRaises(ValueError):classify([],{},[],n+[triangle('C999')])

if __name__=='__main__':unittest.main()
