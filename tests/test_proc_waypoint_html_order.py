"""The title of a coding table is the last paragraph BEFORE the table, in the order of the page, not in the order in which the paragraphs close (a div that holds a p closes after it)."""
import pathlib,sys,unittest
ROOT=pathlib.Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'tools'),str(ROOT/'tests')]
import proc_waypoint_html as P
from test_proc_waypoint_html import invented

TITLE=b'<p>i) ZENAA 1A (RNAV 1 SID RWY 07)</p>'

class TitleOrder(unittest.TestCase):
 def read(self,body,p,ref):return P.read(body,kind='SID',profile=p,reference=ref)
 def test_title_paragraph_inside_a_div_is_still_the_title(self):
  b,p,ref=invented();self.assertIn(TITLE,b)
  out=self.read(b.replace(TITLE,b'<div>Intro line '+TITLE+b'</div>'),p,ref)
  self.assertEqual([t['name'] for t in out['tables']],['ZENAA 1A']);self.assertNotIn('coding-tables-unread',out['warnings'])
 def test_a_div_that_holds_the_title_and_other_text_is_not_a_title_itself(self):
  b,p,ref=invented();out=self.read(b.replace(TITLE,b'<div>Intro line</div>'),p,ref)
  self.assertEqual(out['tables'],[]);self.assertIn('coding-tables-unread',out['warnings'])      # no title at all: the doubt stays, nothing is invented
 def test_two_routes_keep_each_its_own_title_when_the_first_sits_in_a_div(self):
  b,p,ref=invented(routes=2);first=b'<p>i) ZENAA 1A (RNAV 1 SID RWY 07)</p>'
  out=self.read(b.replace(first,b'<div>Intro line '+first+b'</div>'),p,ref)
  self.assertEqual([t['name'] for t in out['tables']],['ZENAA 1A','ZENAB 1A'])
if __name__=='__main__':unittest.main()
