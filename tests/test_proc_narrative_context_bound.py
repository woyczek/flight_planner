import sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'tools'))
import proc_narrative_star as R
def pages(n):
 w=[]
 for i in range(n):
  for text,x,y,width in [('Transition Altitude',10,i*80+10,100),('6000',15,i*80+30,30)]:w.append({'text':text,'x0':x,'x1':x+width,'top':y,'bottom':y+10,'confidence':1})
 return [{'page':1,'words':w}]
class ContextBound(unittest.TestCase):
 def test_eight_context_headings_are_accepted(self):self.assertEqual(R._context(pages(8),'TRANSITIONALTITUDE',int)[0],6000)
 def test_ninth_context_heading_refuses_before_parsing_values(self):
  calls=[]
  with self.assertRaises(ValueError):R._context(pages(9),'TRANSITIONALTITUDE',lambda t:calls.append(t) or int(t))
  self.assertEqual(calls,[])
if __name__=='__main__':unittest.main()
