"""Invented forward-glyph and native-turn geometry, no publisher vectors."""
import copy,json,math,pathlib,sys,tempfile,unittest
from unittest.mock import patch
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'tools/report-vfr'))
import vac_forward_categories as F
import vac_family_directions as D
SHA='b'*64

def inputs(reverse=False,mirror=False,kind='fixed-wing',gap=10,offset=0):
 sign=-1 if mirror else 1
 controls=[[20+gap,offset],[30+gap,offset],[40+gap,offset+sign*10],[40+gap,offset+sign*20]]
 pts=[]
 for i in range(17):
  t=i/16;pts.append([sum(math.comb(3,j)*(1-t)**(3-j)*t**j*controls[j][k] for j in range(4)) for k in (0,1)])
 command=[['m',controls[0]],['c',*controls[1:]]]
 if reverse:pts.reverse();command=[['m',controls[-1]],['c',controls[2],controls[1],controls[0]]]
 ink='green' if kind=='rotorcraft' else 'black';hand='MG' if mirror else 'MD'
 path={'id':'C0:0','closed':False,'commands':command,'pdfXY':pts}
 role={'fragment':'C0:0','ink':ink,'style':'solid','family':'unknown','role':'circuit','source':{'path':path}}
 roles={'sha256':SHA,'page':3,'chartKind':'VAC','rows':[role]}
 glyphs=[{'sha256':SHA,'page':3,'symbols':[{'id':'C10','aircraftKind':kind,'tailPdf':[0,0],'nosePdf':[20,0]}]}]
 circuits=[{'sha256':SHA,'page':3,'chartKind':'VAC','runway':'09L','hand':hand,'source':{'turnRef':'C0'}}]
 return glyphs,roles,circuits

def read(*args,**kw):return F.read(*args) if args else F.read(*inputs(**kw))
class ForwardCategories(unittest.TestCase):
 def test_each_aircraft_kind_both_hands_and_both_native_encodings(self):
  for kind,family in F.KINDS.items():
   for mirror in (False,True):
    for reverse in (False,True):
     x=read(kind=kind,mirror=mirror,reverse=reverse);self.assertEqual(len(x['rows']),1);r=x['rows'][0];self.assertEqual((r['family'],r['hand'],r['runway']),(family,'MG' if mirror else 'MD','09L'));self.assertEqual(r['source']['reverse'],reverse);self.assertFalse(r['source']['geometryAdded']);self.assertTrue(r['requiresReview'])
 def test_exact_forward_gap_and_perpendicular_boundary_and_next(self):
  self.assertEqual(len(read(gap=25,offset=3)['rows']),1)
  for k,v in [('gap',25.001),('offset',3.001),('gap',-4.001)]:self.assertEqual(read(**{k:v})['rows'],[])
  self.assertEqual(len(read(gap=-4)['rows']),1)
 def test_rotation_and_translation_leave_attribution_invariant(self):
  g,r,c=inputs();angle=.63;cs,sn=math.cos(angle),math.sin(angle)
  def tr(p):return [120+cs*p[0]-sn*p[1],250+sn*p[0]+cs*p[1]]
  for s in g[0]['symbols']:s['tailPdf']=tr(s['tailPdf']);s['nosePdf']=tr(s['nosePdf'])
  f=r['rows'][0]['source']['path'];f['commands']=[[z[0],*[tr(p) for p in z[1:]]] for z in f['commands']];f['pdfXY']=[tr(p) for p in f['pdfXY']];self.assertEqual(read(g,r,c)['rows'][0]['hand'],'MD')
 def test_never_invents_a_runway_or_borrows_a_parallel_strip(self):
  g,r,c=inputs();self.assertEqual(read(g,r,[])['rows'],[]);c.append({**c[0],'runway':'09R'});self.assertEqual(read(g,r,c)['rows'],[])
 def test_hand_disagreement_does_not_change_the_source(self):
  g,r,c=inputs();c[0]['hand']='MG';x=read(g,r,c);self.assertEqual(x['rows'],[]);self.assertEqual(x['unresolved'][0]['reason'],'forward-hand-conflict');self.assertEqual(c[0]['hand'],'MG')
 def test_ambiguous_path_and_two_symbols_never_choose_the_nearest(self):
  g,r,c=inputs();z=copy.deepcopy(r['rows'][0]);z['fragment']='C1:0';z['source']['path']['id']='C1:0';r['rows'].append(z);self.assertEqual(read(g,r,c)['unresolved'][0]['reason'],'ambiguous-forward-turn')
  g,r,c=inputs();g[0]['symbols'].append({**g[0]['symbols'][0],'id':'C11'});self.assertEqual(read(g,r,c)['rows'],[])
 def test_wrong_ink_and_departure_ink_do_not_bind(self):
  for ink in ('green','purple'):
   g,r,c=inputs();r['rows'][0]['ink']=ink;self.assertEqual(read(g,r,c)['rows'],[])
 def test_bad_identity_coordinates_commands_and_duplicate_refs_refuse(self):
  for what in ('source','page','nan','command','duplicate','sample','glyph-kind-type'):
   g,r,c=inputs()
   if what=='glyph-kind-type':g[0]['symbols'][0]['aircraftKind']=[]
   if what=='source':g[0]['sha256']='a'*64
   if what=='page':c[0]['page']=4
   if what=='nan':g[0]['symbols'][0]['nosePdf'][0]=float('nan')
   if what=='command':r['rows'][0]['source']['path']['commands'][1][0]='x'
   if what=='duplicate':r['rows']*=2
   if what=='sample':r['rows'][0]['source']['path']['pdfXY'][-1][1]+=1
   with self.assertRaises(ValueError,msg=what):read(g,r,c)
 def test_full_path_bound_then_one_more(self):
  g,r,c=inputs();g[0]['symbols']=[];template=r['rows'][0]
  r['rows']=[]
  for i in range(1536):
   z=copy.deepcopy(template);z['fragment']='C'+str(i)+':0';z['source']['path']['id']=z['fragment'];r['rows'].append(z)
  self.assertEqual(read(g,r,[])['stats']['paths'],1536);r['rows'].append(copy.deepcopy(template))
  with self.assertRaises(ValueError):read(g,r,[])
 def test_actual_98304_commands_and_one_more(self):
  g,r,c=inputs();g[0]['symbols']=[];r['rows']=[]
  for i in range(1536):
   p={'id':'C'+str(i)+':0','closed':False,'commands':[['m',[0,0]]]+[['l',[j,0]] for j in range(1,64)],'pdfXY':[[0,0],[63,0]]};r['rows'].append({'fragment':p['id'],'ink':'black','source':{'path':p}})
  self.assertEqual(read(g,r,[])['stats']['commands'],98304);r['rows'][0]['source']['path']['commands'].insert(1,['l',[0,0]])
  with self.assertRaises(ValueError):read(g,r,[])
 def test_actual_60000_samples_and_one_more(self):
  g,r,c=inputs();g[0]['symbols']=[];r['rows']=[]
  for i in range(3):
   p={'id':'C'+str(i)+':0','closed':False,'commands':[['m',[0,0]],['l',[1,0]]],'pdfXY':[[0,0]]*19999+[[1,0]]};r['rows'].append({'fragment':p['id'],'ink':'black','source':{'path':p}})
  self.assertEqual(read(g,r,[])['stats']['samples'],60000);r['rows'][0]['source']['path']['pdfXY'].pop(0);z=copy.deepcopy(r['rows'][0]);z['fragment']='C4:0';z['source']['path']['id']='C4:0';z['source']['path']['pdfXY']=[[0,0],[1,0]];r['rows'].append(z)
  with self.assertRaises(ValueError):read(g,r,[])
 def test_64_symbols_and_per_report_next_refusal(self):
  g,r,c=inputs();s=g[0]['symbols'][0];g=[copy.deepcopy(g[0]),copy.deepcopy(g[0])]
  for j,report in enumerate(g):report['symbols']=[{**s,'id':'C'+str(i+32*j+10)} for i in range(32)]
  self.assertEqual(read(g,r,[])['stats']['symbols'],64);g[0]['symbols'].append({**s,'id':'C100'})
  with self.assertRaises(ValueError):read(g,r,[])
 def test_exact_work_and_output_bounds_then_excess(self):
  x=read();n=len(json.dumps(x,ensure_ascii=False,allow_nan=False,separators=(',',':')))
  for key,val in [('MAX_CHECKS',x['stats']['checks']),('MAX_OUTPUT',n)]:
   with patch.object(F,key,val):self.assertEqual(read(),x)
   with patch.object(F,key,val-1),self.assertRaises(ValueError):read()
 def test_category_binding_is_scoped_to_its_hand_and_suffix(self):
  g,r,c=inputs(kind='glider');x=read(g,r,c);roles=copy.deepcopy(r);roles['rows'][0].update({'family':'unknown','style':'dashed','role':'circuit'});page={'pdfPage':3,'circuits':c,'traceRoleEvidence':roles,'forwardCategoryEvidence':x};result=D.read([page],sha256=SHA,kind='VAC')['runways'][0];self.assertEqual(result['families'][0]['family'],'glider');self.assertIsNone(result['preferredHand']);self.assertEqual(result['verdict'],'doute')
  page['circuits'][0]['runway']='09R';result=D.read([page],sha256=SHA,kind='VAC')['runways'][0];self.assertEqual(result['families'][0]['family'],'unknown')
 def test_family_conflict_stays_unknown_and_foreign_binding_refuses(self):
  g,r,c=inputs();x=read(g,r,c);r['rows'][0].update({'family':'glider','style':'solid','role':'circuit'});p={'pdfPage':3,'circuits':c,'traceRoleEvidence':r,'forwardCategoryEvidence':x};self.assertEqual(D.read([p],sha256=SHA,kind='VAC')['runways'][0]['families'][0]['family'],'unknown');x['sha256']='a'*64
  with self.assertRaises(ValueError):D.read([p],sha256=SHA,kind='VAC')
  x['sha256']=SHA
  for field in ('family','fragment'):
   old=x['rows'][0][field];x['rows'][0][field]=[]
   with self.assertRaises(ValueError):D.read([p],sha256=SHA,kind='VAC')
   x['rows'][0][field]=old
 def test_repeat_without_io_prior_output_or_base_is_identical(self):
  import builtins
  args=inputs();saved=copy.deepcopy(args);expected=json.dumps(read(*args),sort_keys=True)
  with tempfile.TemporaryDirectory() as d:
   for prior in (False,True):
    if prior:
     for name in ('previous.json','aerodromes.json'):(pathlib.Path(d)/name).write_text('{}')
    with patch.object(builtins,'open',side_effect=AssertionError('IO')):self.assertEqual(json.dumps(read(*args),sort_keys=True),expected)
  self.assertEqual(args,saved)
if __name__=='__main__':unittest.main()
