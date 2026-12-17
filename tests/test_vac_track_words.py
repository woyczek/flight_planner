"""Invented native rotated words and exact finite frame/word bounds."""
import copy,math,pathlib,sys,types,unittest
sys.path[:0]=[str(pathlib.Path(__file__).resolve().parents[1]/'tools/report-vfr'),str(pathlib.Path(__file__).parent)]
import vac_track_words as W
from test_vac_font_labels import char
SHA='a'*64
class Words(unittest.TestCase):
 def test_rotated_altitude_words_keep_original_boxes_without_mutating_chars(self):
  chars=[];u=(math.cos(.7),math.sin(.7))
  for i,t in enumerate('1500'):
   x,y=100+5*i*u[0],120+5*i*u[1];c=char(0,x,text=t);c.update(top=y-5,bottom=y+3,matrix=(u[0],-u[1],u[1],u[0],x,1000-y),adv=5);chars.append(c)
  original=copy.deepcopy(chars);r=W.read(types.SimpleNamespace(chars=chars,height=1000),{},sha256=SHA,number=1);self.assertEqual(chars,original);self.assertEqual(r['words'][0]['text'],'1500');self.assertEqual(r['words'][0]['box'][0],100);self.assertEqual(r['stats']['rotated'],4)
 def test_exact_512_local_frames_then_one_more_refused(self):
  chars=[]
  for i in range(W.MAX_FRAMES+1):
   c=char(0,100,text='X',font='Invented'+str(i));c.update(matrix=(.8,-.6,.6,.8,100,900),adv=5);chars.append(c)
  page=types.SimpleNamespace(chars=chars[:-1],height=1000);self.assertEqual(len(W.read(page,{},sha256=SHA,number=1)['words']),W.MAX_FRAMES);page.chars=chars
  with self.assertRaises(ValueError):W.read(page,{},sha256=SHA,number=1)
 def test_exact_word_bound_and_one_more(self):
  chars=[]
  for i in range(W.MAX_WORDS+1):
   c=char(0,(i%100)*15,text='X');y=(i//100)*15;c.update(top=y,bottom=y+8,doctop=y);chars.append(c)
  page=types.SimpleNamespace(chars=chars[:-1],height=1000);self.assertEqual(len(W.read(page,{},sha256=SHA,number=1)['words']),W.MAX_WORDS);page.chars=chars
  with self.assertRaises(ValueError):W.read(page,{},sha256=SHA,number=1)
if __name__=='__main__':unittest.main()
