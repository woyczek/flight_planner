"""Invented intermediate source breaks, no national data or base lookup."""
import copy,io,json,pathlib,sys,unittest
ROOT=pathlib.Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'tools'),str(ROOT/'tools/report-vfr'),str(ROOT/'tests')]
import vac_drawn_tracks as M,vac_cartographic_symbols as S,chart_reference_facts as R,vac_auto as A
from test_vac_drawn_tracks import inputs
from test_vac_complex_traces import stroke
from test_vac_triangle_references import triangle
from test_vac_auto_circuits import invented_pdf


def scene(reverse=False,extra=False,both=False,ink='black'):
 q=[[80,100],[100,100],[102,104],[104,96],[106,104],[108,96],[110,104],[112,96],[114,100],[160,100]]
 if extra:q.insert(-1,[137,100])
 if reverse:q.reverse()
 o=stroke('C0',[['m',q[0]]]+[['l',p]for p in q[1:]]);o['linewidth']=1.4
 color={'black':[0,0,0],'green':[0,.8,0],'purple':[.7,0,.7]}[ink];o['stroking_color']=color
 objects=[o,triangle('C2',160.2)]
 if both:objects.append(triangle('C3',79.8))
 return objects

def read(objects=None):
 objects=scene()if objects is None else objects;v=inputs(objects,[],text='VISUAL APPROACH');v['native']=objects;return M.read(**v)

class IntermediateReferences(unittest.TestCase):
 def test_break_in_middle_becomes_two_source_points(self):
  objects=scene();saved=copy.deepcopy(objects);v=read(objects);self.assertEqual(objects,saved);self.assertEqual(v['traces'][0]['pointsPdf'],[[80,100],[160.2,100]]);self.assertFalse(v['traces'][0]['metadata']['hands'])
 def test_reverse_source_paint_order_does_not_invent_direction(self):
  for reverse in (False,True):
   v=read(scene(reverse=reverse));self.assertEqual(v['traces'][0]['pointsPdf'],[[80,100],[160.2,100]]);self.assertFalse(v['traces'][0]['metadata']['directionSigns'])
 def test_two_unique_native_markers_extend_both_ends(self):
  v=read(scene(both=True));p=v['pointReferenceExtensions'][0];self.assertEqual(p['startPdf'],[79.8,100]);self.assertEqual(p['endPdf'],[160.2,100]);self.assertIn('startTarget',p)
 def test_marker_color_does_not_change_track_category_or_phase(self):
  for ink,typ,phase in [('black',['all'],None),('green',['helicopter'],None),('purple',['all'],'departure')]:
   v=read(scene(ink=ink));m=v['traces'][0]['metadata'];self.assertEqual(m['aircraftTypes'],typ);self.assertEqual(m['phase'],phase)
 def test_one_redundant_collinear_vertex_retains_its_native_proof(self):
  v=read(scene(extra=True));self.assertEqual(len(v['pointReferenceExtensions'][0]['symbolPointsPdf']),11);self.assertEqual(v['traces'][0]['pointsPdf'],[[80,100],[160.2,100]])
 def test_more_than_one_extra_vertex_or_real_turn_is_not_repaired(self):
  for mode in ('two','turn'):
   objects=scene(extra=True)
   if mode=='two':objects[0]['path'].insert(-1,['l',[145,100]])
   else:objects[0]['path'][-2][1][1]=100.2
   self.assertFalse(read(objects).get('pointReferenceExtensions'))
 def test_ambiguous_marker_refuses_instead_of_selecting_nearest(self):
  objects=scene();objects.append(triangle('C4',161));v=read(objects);self.assertFalse(v.get('pointReferenceExtensions'));self.assertFalse(v['traces']);self.assertEqual(v['cartographicSymbols'][0]['reason'],'ambiguous-triangle-target')
 def test_common_procedure_capture_accepts_intermediate_and_eleven_vertices(self):
  import pdfplumber
  from pypdf import PdfReader
  for kind in ('SID','STAR','IAC'):
   for extra in (False,True):
    objects=scene(extra=extra)
    for o in objects:o['fill']=False
    body=invented_pdf({'size':[360,300],'objects':objects,'labels':[],'extraLines':[kind+' RWY 09']})
    with pdfplumber.open(io.BytesIO(body))as pdf:v=R.read(pdf.pages[0],PdfReader(io.BytesIO(body)).pages[0].get('/Resources',{}),sha256='a'*64,number=1)
    self.assertEqual(v['rows'][0]['endPdf'],[160.2,100]);self.assertEqual(len(v['rows'][0]['symbolPointsPdf']),11 if extra else 10)
 def test_native_candidate_reaches_compact_map_transport(self):
  import pdf_vac_child as C,aero_chart_local as L,aero_traces as T
  v=read();cal={'longitude':[0,10,500,15],'latitude':[0,30,500,25]};f=A.drawn_features(v,cal,'ZZZZ','VACH',2);tracks=json.loads(C.tracks_of({'calibration':cal,'features':f,'traceModel':v}));self.assertTrue(L.check_tracks(tracks,'a'*64));self.assertEqual(tracks[0][1],[[[80.,100.],[160.2,100.]]]);self.assertEqual(T._served(tracks,[500,500],{'media':[0,0,500,500],'rotate':0})['state'],'ok')

 def test_old_packets_keep_their_closed_ten_vertex_form(self):
  from test_chart_reference_facts import ChartReferences
  doc,_=ChartReferences().source_read('SID');v=doc['pointReferences']
  for version in (1,2):
   old=copy.deepcopy(v);old['reader']['version']=version;R.check(old);old['rows'][0]['symbolPointsPdf'].append([10,10])
   with self.assertRaises(ValueError):R.check(old)

 def test_existing_named_reference_wins_over_nearby_source_marker(self):
  from test_vac_cartographic_symbols import scene as circled
  objects,words=circled();objects.append(triangle('C3',100));v=inputs(objects,words,text='VISUAL APPROACH');v['native']=objects;r=M.read(**v)
  self.assertEqual(r['pointReferences'][0]['target']['id'],'Q1');self.assertFalse(r.get('pointReferenceExtensions'));self.assertFalse(r['traces'])

 def test_colored_point_circles_keep_their_own_identifier(self):
  from test_vac_cartographic_symbols import scene as circled
  for color in ([0,.8,0],[.7,0,.7]):
   objects,words=circled()
   for o in objects:o.update(stroking_color=color,non_stroking_color=color)
   v=inputs(objects,words,text='VISUAL APPROACH');v['native']=objects;r=M.read(**v)
   self.assertEqual(r['pointReferences'][0]['target']['id'],'Q1');self.assertFalse(r['traces'])
  for color in ([0,0,1],[1,0,0]):
   objects,words=circled();objects[2]['stroking_color']=color
   v=inputs(objects,words,text='VISUAL APPROACH');v['native']=objects;r=M.read(**v);self.assertIsNone(r['pointReferences'][0]['target'])

 def test_four_tooth_family_and_one_extra_vertex_are_source_references(self):
  for reverse in (False,True):
   for extra in (False,True):
    q=[[80,100],[100,100],[102,103],[104,97],[106,103],[108,97],[110,100],[160,100]]
    if extra:q.insert(-1,[135,100])
    if reverse:q.reverse()
    objects=scene();objects[0]['path']=[['m',q[0]]]+[['l',p]for p in q[1:]]
    v=read(objects);self.assertEqual(v['traces'][0]['pointsPdf'],[[80,100],[160.2,100]]);self.assertEqual(len(v['pointReferenceExtensions'][0]['symbolPointsPdf']),9 if extra else 8)
    if not reverse:
     import pdfplumber
     from pypdf import PdfReader
     for kind in ('SID','STAR','IAC'):
      pdf_objects=copy.deepcopy(objects)
      for o in pdf_objects:o['fill']=False
      body=invented_pdf({'size':[360,300],'objects':pdf_objects,'labels':[],'extraLines':[kind+' RWY 09']})
      with pdfplumber.open(io.BytesIO(body))as pdf:packet=R.read(pdf.pages[0],PdfReader(io.BytesIO(body)).pages[0].get('/Resources',{}),sha256='a'*64,number=1)
      self.assertEqual(len(packet['rows'][0]['symbolPointsPdf']),9 if extra else 8)
    objects[0]['path'][3][1][1]=100
    self.assertFalse(read(objects).get('pointReferenceExtensions'))

if __name__=='__main__':unittest.main()
