"""Invented compound sailplane silhouettes, no original chart vectors."""
import copy,json,math,pathlib,sys,tempfile,unittest
from unittest.mock import patch
sys.path[:0]=[str(pathlib.Path(__file__).resolve().parents[1]/'tools/report-vfr'),str(pathlib.Path(__file__).parent)]
import vac_glider_glyphs as G
SHA='e'*64

def glider(ref='C0',span=44,tail=6.4):
 h=span/2;t=tail/2;pts=[(-.5,0),(-t,0),(-t,1),(-.5,1),(-.5,11),(-h,12),(-h,12.5),(-1,13),(-.5,17),(0,18),(.5,17),(1,13),(h,12.5),(h,12),(.5,11),(.5,1),(t,1),(t,0),(.5,0)]
 return {'ref':ref,'stroke':True,'fill':True,'linewidth':.2,'stroking_color':[0,0,0],'non_stroking_color':[.7,.7,.7],'path':[['m',[200+pts[0][0],200+pts[0][1]]]]+[['l',[200+x,200+y]] for x,y in pts[1:]]+[['h']]}

def read(objects=None):return G.read([glider()] if objects is None else objects,sha256=SHA,page=1)

class GliderGlyphs(unittest.TestCase):
 def test_single_compound_body_wings_tail_is_a_distinct_glider(self):
  obj=glider();saved=copy.deepcopy(obj);r=read([obj]);self.assertEqual(obj,saved);s=r['symbols'][0];self.assertEqual(s['aircraftKind'],'glider');self.assertEqual(s['source']['commands'],obj['path']);self.assertGreater(s['directionPdf'][1],.99);self.assertEqual(set(r),{'schema','sha256','page','symbols','rejected','stats','requiresReview','unread'});self.assertTrue(r['requiresReview'])
 def test_missing_tail_or_short_motor_wings_or_open_outline_is_not_glider(self):
  for obj in (glider(tail=1),glider(span=24)) :self.assertEqual(read([obj])['symbols'],[])
  obj=glider();obj['path'].pop();self.assertEqual(read([obj])['symbols'],[])
 def test_rotation_reflection_and_paint_reversal_preserve_source_kind_and_direction(self):
  for angle,reflect in ((37,False),(151,False),(0,True)):
   obj=glider();a=math.radians(angle)
   for c in obj['path']:
    for p in c[1:]:
     x,y=p[0]-200,p[1]-200;x=-x if reflect else x;p[:]=[400+x*math.cos(a)-y*math.sin(a),400+x*math.sin(a)+y*math.cos(a)]
   r=read([obj]);self.assertEqual(len(r['symbols']),1);u=r['symbols'][0]['directionPdf'];self.assertGreater(u[0]*-math.sin(a)+u[1]*math.cos(a),.99)
  obj=glider();pts=[c[1] for c in obj['path'] if len(c)>1];obj['path']=[['m',pts[-1]]]+[['l',p] for p in reversed(pts[:-1])]+[['h']];self.assertEqual(read([obj])['symbols'][0]['aircraftKind'],'glider')
 def test_32_gliders_then_33_refuses_and_symbol_bound_is_independent(self):
  objects=[]
  for i in range(32):
   obj=glider('C'+str(i))
   for c in obj['path']:
    for p in c[1:]:p[0]+=(i%8)*100;p[1]+=(i//8)*100
   objects.append(obj)
  self.assertEqual(len(read(objects)['symbols']),32)
  with self.assertRaises(ValueError):read(objects+[glider('C32')])
  with patch.object(G,'MAX_SYMBOLS',31),self.assertRaises(ValueError):read(objects)
 def test_exact_work_sample_output_and_shape_bounds(self):
  r=read();n=len(json.dumps(r,ensure_ascii=False,allow_nan=False,separators=(',',':')))
  for key,val in (('MAX_CHECKS',r['stats']['checks']),('MAX_SAMPLES',r['stats']['samples']),('MAX_OUTPUT',n),('MAX_SHAPES',1)):
   with patch.object(G,key,val):self.assertEqual(read(),r)
   with patch.object(G,key,val-1),self.assertRaises(ValueError):read()
 def test_full_source_object_and_command_bounds(self):
  objects=[{'ref':'C'+str(i),'path':[]} for i in range(6000)];self.assertEqual(read(objects)['stats']['objects'],6000)
  with self.assertRaises(ValueError):read(objects+[{'ref':'C6000','path':[]}])
  obj={'ref':'C0','path':[['h']]*250000};self.assertEqual(read([obj])['stats']['commands'],250000);obj['path'].append(['h'])
  with self.assertRaises(ValueError):read([obj])
 def test_foreign_identity_damaged_commands_and_no_base_or_previous_output(self):
  import builtins
  with self.assertRaises(ValueError):G.read([],sha256=SHA,page=2001)
  obj=glider();obj['path'][1]=['l',[float('nan'),1]];self.assertEqual(read([obj])['symbols'],[])
  expected=json.dumps(read(),sort_keys=True)
  with tempfile.TemporaryDirectory() as d:
   for prior in (False,True):
    if prior:
     for name in ('previous.json','aerodromes.json'):(pathlib.Path(d)/name).write_text('{}')
    with patch.object(builtins,'open',side_effect=AssertionError('unexpected IO')):self.assertEqual(json.dumps(read(),sort_keys=True),expected)

if __name__=='__main__':unittest.main()
