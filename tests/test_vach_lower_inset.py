"""Invented independent lower VACH panels; no base or other chart input."""
import copy,json,pathlib,sys,types,unittest
sys.path[:0]=[str(pathlib.Path(__file__).resolve().parents[1]/'tools/report-vfr')]
import vac_auto as A


def box(a,b,c,d):return dict(x0=a,top=b,x1=c,bottom=d,width=c-a,height=d-b)
def word(text,x,y):return dict(text=text,x0=x,x1=x+4,top=y,bottom=y+8)
def scene(north=True,scale=False):
 p=types.SimpleNamespace(width=420,height=595,rects=[box(70,410,250,510)],lines=[box(50,404,403,404)],curves=[box(90+i*4,435,92+i*4,437) for i in range(10)],chars=[])
 if north:p.chars=[word('N',90,420)]
 if scale:p.chars=[word('0',90,420),word('5',140,420),word('0',144,420),word('0',148,420),word('m',155,420)]
 return p
EXTENT=[50,112,403,404]
def read(p):return A.second_drawing(p,EXTENT)

class LowerVachInset(unittest.TestCase):
 def test_partial_width_plan_is_not_the_main_map(self):
  p=scene();saved=copy.deepcopy(p.__dict__);frame,drawings=read(p)
  self.assertEqual(frame,EXTENT);self.assertEqual(drawings,[[70.3,410.3,249.7,509.7]])
  self.assertEqual(p.__dict__,saved)
 def test_scale_alone_is_sufficient_and_no_marker_is_not_a_map(self):
  self.assertTrue(read(scene(False,True))[1]);self.assertEqual(read(scene(False,False))[1],[])
 def test_no_drawn_rectangle_or_bottom_rule_never_guesses_a_plan(self):
  p=scene();p.rects=[];self.assertEqual(read(p)[1],[])
  p=scene();p.lines=[];self.assertEqual(read(p),(None,[]))
 def test_dimensioned_fato_and_outside_footer_are_not_hidden(self):
  p=scene();p.chars+=[word('FATO : 15 x 15 m',100,450)];self.assertEqual(read(p)[1],[])
  p=scene();p.rects=[box(70,410,250,590)];self.assertEqual(read(p)[1],[])
 def test_exact_ten_marks_then_one_missing(self):
  self.assertTrue(read(scene())[1]);p=scene();p.curves.pop();self.assertEqual(read(p)[1],[])
 def test_exact_four_regions_then_next_refuses_without_prefix(self):
  p=scene();frame=EXTENT;r=[([70,410,250,475],475)]
  self.assertTrue(A.independent_drawings(p,frame,r,None))
  # Four disjoint supplied regions fit the existing page-space bound.
  p.curves=[];p.chars=[];regions=[]
  for i in range(4):
   x=50+85*i;regions.append(([x,410,x+80,480],480));p.chars.append(word('N',x+5,420));p.curves += [box(x+10+j*3,440,x+12+j*3,442) for j in range(10)]
  self.assertEqual(len(A.independent_drawings(p,frame,regions,None)),4)
  self.assertEqual(A.independent_drawings(p,frame,regions+[([50,485,130,555],555)],None),[])
 def test_overlapping_panels_refuse_and_replay_is_byte_identical(self):
  p=scene();r=[([70,410,250,475],475)]
  self.assertEqual(A.independent_drawings(p,EXTENT,r+r,None),[])
  a=json.dumps(read(p),sort_keys=True);self.assertEqual(a,json.dumps(read(p),sort_keys=True))

if __name__=='__main__':unittest.main()
