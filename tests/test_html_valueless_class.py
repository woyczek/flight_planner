"""Invented HTML boolean class attributes never escape as AttributeError."""
import pathlib,sys,unittest
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'tools'))
from aip.presentation_attrs import capture
from aip.notice_text import visible_text
from aip.common import Refusal

class ValuelessClass(unittest.TestCase):
 def test_cells_and_blocks_with_boolean_empty_or_missing_class(self):
  for attr in ('class','class=""',''):
   for visible in (False,True):
    s='<html><body><p '+attr+'>Shown</p><table><tr><td '+attr+'>Cell</td></tr></table></body></html>'
    r=capture(s,visible_only=visible)
    self.assertEqual(r['paragraphs'][0]['text'],'Shown');self.assertEqual(r['tables'][0]['rows'][0][0]['text'],'Cell')
   self.assertIn('Cell',visible_text('<table><tr><td '+attr+'>Cell</td></tr></table>'))
 def test_boolean_class_does_not_clear_hidden_or_deleted_ancestors(self):
  for attr in ('hidden','style="display:none"','class="deleted"','class="sdParams"'):
   s='<div '+attr+'><p class>Secret</p><table><tr><td class>HiddenCell</td></tr></table></div><p>Shown</p>'
   self.assertNotIn('Secret',visible_text(s));self.assertNotIn('HiddenCell',visible_text(s));self.assertIn('Shown',visible_text(s))
   r=capture(s,visible_only=True);self.assertEqual([p['text']for p in r['paragraphs']],['Shown'])
 def test_repeat_and_input_preservation(self):
  s='<table><tr><td class>Invented</td></tr></table>'
  self.assertEqual(capture(s),capture(s));self.assertEqual(visible_text(s),visible_text(s))

if __name__=='__main__':unittest.main()
