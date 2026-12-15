"""Invented geometric aircraft pictograms, never copied publisher vectors."""
import copy,json,math,pathlib,sys,unittest
from unittest.mock import patch
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'tools/report-vfr'))
import vac_aircraft_glyphs as G
SHA='a'*64

def poly(ref,points,paint='grey',width=.2):
 return {'ref':ref,'path':[['m',list(points[0])]]+[['l',list(p)] for p in points[1:]]+[['h']],'stroke':True,'fill':True,'linewidth':width,'stroking_color':[0,0,0] if paint=='grey' else [0,1,0],'non_stroking_color':[.7,.7,.7] if paint=='grey' else [0,1,0]}
def rect(ref,x0,y0,x1,y1,paint='grey',width=.2):return poly(ref,[(x0,y0),(x1,y0),(x1,y1),(x0,y1)],paint,width)
def plane():return [rect('C0',100,99,120,101),rect('C1',111,88,113,99),rect('C2',111,101,113,112),rect('C3',99.5,95,100.5,105)]
def rotor():
 objects=[poly('C10',[(220,100),(214,99.5),(199,98),(194,99),(194,101),(199,102),(214,100.5)],'green',.15),rect('C11',214.5,97,215.5,103,'green',.15)]
 for i in range(3):
  theta=i*2*math.pi/3;u=[math.cos(theta),math.sin(theta)];v=[-u[1],u[0]];a=[204+.8*u[0],100+.8*u[1]];b=[204+11*u[0],100+11*u[1]];objects.append(poly('C'+str(12+i),[[p[k]+sign*.3*v[k] for k in (0,1)] for p,sign in [(a,1),(b,1),(b,-1),(a,-1)]],'green',.15))
 return objects

def read(objects=None):return G.read(plane()+rotor() if objects is None else objects,sha256=SHA,page=2,bounds=[0,0,1000,1000])

class AircraftGlyphs(unittest.TestCase):
 def test_plane_and_rotor_have_opposite_explicit_nose_directions(self):
  o=plane()+rotor();before=copy.deepcopy(o);r=read(o);self.assertEqual(o,before);s={s['aircraftKind']:s for s in r['symbols']};self.assertEqual(set(s),{'fixed-wing','rotorcraft'});self.assertGreater(s['fixed-wing']['directionPdf'][0],.99);self.assertLess(s['rotorcraft']['directionPdf'][0],-.99);self.assertEqual(len(s['fixed-wing']['sourceShapes']),4);self.assertEqual(len(s['rotorcraft']['sourceShapes']),5);self.assertTrue(all(v['requiresReview'] for v in s.values()));self.assertEqual(r['sha256'],SHA);self.assertEqual(r['page'],2)
 def test_fill_only_curved_parts_ignore_unpainted_outline_state(self):
  objects=plane()
  for o in objects:
   o['stroke']=False;o['linewidth']=900;o['stroking_color']=[1,0,1]
   # An invented rounded outline with the same silhouette and source corners.
   c=o['path'][1];a=o['path'][0][1];b=c[1];o['path'][1]=['c',a,b,b]
  r=read(objects);self.assertEqual(len(r['symbols']),1);self.assertEqual(r['symbols'][0]['aircraftKind'],'fixed-wing');self.assertTrue(all(x['stroke'] is None and x['linewidth'] is None for x in r['symbols'][0]['sourceShapes']))
  for o in objects:o['stroke']=True
  self.assertEqual(read(objects)['symbols'],[])
 def test_fill_only_building_rectangles_are_outside_the_curved_part_family(self):
  objects=plane()
  for o in objects:o['stroke']=False
  self.assertEqual(read(objects)['symbols'],[])
 def test_whole_pdf_can_read_category_glyphs_without_geographic_calage(self):
  import io,tempfile,hashlib,vac_auto as V
  from pypdf import PdfReader,PdfWriter
  from pypdf.generic import DecodedStreamObject,NameObject
  from test_vac_caption_mask_turns import original
  pdf=PdfReader(io.BytesIO(original()));writer=PdfWriter();writer.add_page(pdf.pages[0]);page=writer.pages[0];ops=['.7 g 999 w']
  for o in plane():
   path=copy.deepcopy(o['path']);a,b=path[0][1],path[1][1];path[1]=['c',a,b,b]
   for c in path:ops.append(' '.join(str(v) for p in c[1:] for v in (p[0],400-p[1]))+' '+c[0])
   ops.append('f')
  stream=DecodedStreamObject();stream.set_data(page.get_contents().get_data().replace(b'LAT: 23 00 00 N LONG: 030 00 00 E',b'INVENTED DATA')+b'\n'+'\n'.join(ops).encode('ascii'));page[NameObject('/Contents')]=writer._add_object(stream);body=io.BytesIO();writer.write(body)
  with tempfile.TemporaryDirectory() as d:
   p=pathlib.Path(d)/'invented.pdf';p.write_bytes(body.getvalue());entry={'icao':'ZZZZ','sources':{'VAC':{'file':str(p),'sha256':hashlib.sha256(body.getvalue()).hexdigest()}}};r=V.automatic_seed(entry);g=r['vac']['aircraftGlyphCandidates']['VAC'][0];self.assertTrue(g['symbols']);self.assertIn('source-page-scope-unqualified',g['unread']);self.assertIsNone(r['sources']['VAC']['pages'][0]['calibration'])
 def test_missing_wing_tail_or_rotor_blade_cannot_be_a_complete_pictogram(self):
  for objects in (plane()[:3],plane()[:2]+plane()[3:],rotor()[:-1]):self.assertEqual(read(objects)['symbols'],[])
 def test_building_rectangle_or_pad_cross_is_not_an_aircraft(self):
  self.assertEqual(read([rect('C0',100,100,120,104),rect('C1',108,90,112,114)])['symbols'],[])
 def test_ambiguous_tail_placement_cannot_choose_a_nose(self):
  objects=plane();objects.append(rect('C4',119.5,95,120.5,105));self.assertEqual(read(objects)['symbols'],[])
 def test_rotation_reflection_and_source_paint_order_do_not_choose_a_wrong_nose(self):
  for theta,reflect in [(37,False),(151,False),(0,True)]:
   objects=plane()+rotor();angle=math.radians(theta)
   def transform(p):
    x=(-p[0] if reflect else p[0])-150;y=p[1]-100;return [500+x*math.cos(angle)-y*math.sin(angle),500+x*math.sin(angle)+y*math.cos(angle)]
   for o in objects:
    for c in o['path']:
     for i in range(1,len(c)):c[i]=transform(c[i])
   r=read(objects);reverse=read(list(reversed(objects)));self.assertEqual(r['symbols'],reverse['symbols']);self.assertEqual(len(r['symbols']),2)
   expected=[(-1 if reflect else 1)*math.cos(angle),(-1 if reflect else 1)*math.sin(angle)];p=next(s for s in r['symbols'] if s['aircraftKind']=='fixed-wing');self.assertGreater(sum(a*b for a,b in zip(p['directionPdf'],expected)),.99)
 def test_exact_work_and_output_limits_then_one_beyond(self):
  r=read();work=r['stats']['checks'];chars=len(json.dumps(r,ensure_ascii=False,allow_nan=False,separators=(',',':')))
  with patch.object(G,'MAX_CHECKS',work),patch.object(G,'MAX_OUTPUT',chars):self.assertEqual(read(),r)
  for key,value in [('MAX_CHECKS',work-1),('MAX_OUTPUT',chars-1)]:
   with patch.object(G,key,value),self.assertRaises(ValueError):read()
 def test_128_source_shapes_and_32_symbols_then_one_more_refuses(self):
  objects=[]
  for n in range(32):
   for i,o in enumerate(plane()):
    o['ref']='C'+str(n*4+i)
    for c in o['path']:
     for k in range(1,len(c)):c[k]=[c[k][0]+(n%8)*70,c[k][1]+(n//8)*100]
    objects.append(o)
  r=read(objects);self.assertEqual(r['stats']['shapes'],G.MAX_SHAPES);self.assertEqual(len(r['symbols']),G.MAX_SYMBOLS)
  with self.assertRaises(ValueError):read(objects+[rect('C999',800,800,805,801)])
  with patch.object(G,'MAX_SYMBOLS',31),self.assertRaises(ValueError):read(objects)
 def test_source_object_and_command_limits_at_limit_and_one_more(self):
  o=[{'ref':'C'+str(i),'path':[]} for i in range(G.MAX_OBJECTS)];self.assertEqual(read(o)['stats']['objects'],G.MAX_OBJECTS)
  with self.assertRaises(ValueError):read(o+[{'ref':'L1','path':[]}])
  obj={'ref':'C0','path':[['h']]*G.MAX_COMMANDS};self.assertEqual(read([obj])['stats']['commands'],G.MAX_COMMANDS);obj['path'].append(['h'])
  with self.assertRaises(ValueError):read([obj])
 def test_selected_invalid_path_is_counted_unread_not_absence(self):
  o=plane()[0];o['path'][1]=['unknown',[10,10]];r=read([o]);self.assertEqual(r['symbols'],[]);self.assertEqual(r['rejected'][0]['reason'],'pictogram-shape-unread')
 def test_unknown_frame_and_foreign_identity_are_not_absence(self):
  self.assertIn('map-frame-unread',G.read([],sha256=SHA,page=2,bounds=None)['unread'])
  for sha,page in [('A'*64,2),(SHA,0),(SHA,2001)]:
   with self.assertRaises(ValueError):G.read([],sha256=sha,page=page,bounds=[0,0,500,500])
 def test_replay_and_prior_base_presence_do_not_change_source_bytes(self):
  import tempfile,os
  expected=json.dumps(read(),sort_keys=True);old=os.getcwd()
  with tempfile.TemporaryDirectory() as name:
   try:
    os.chdir(name);self.assertEqual(json.dumps(read(),sort_keys=True),expected)
    for family in ('proc/2030-01-01','sia/base','sia/vfr','local/charts'):
     p=pathlib.Path(family);p.mkdir(parents=True,exist_ok=True);(p/'ZZZZ.json').write_text('invented invalid prior product',encoding='utf-8')
    self.assertEqual(json.dumps(read(),sort_keys=True),expected)
   finally:os.chdir(old)
 def test_no_disk_access(self):
  import builtins
  with patch.object(builtins,'open',side_effect=AssertionError('unexpected IO')):self.assertEqual(read(),read())

if __name__=='__main__':unittest.main()
