"""Invented wrapped condition notes are kept without inventing their meaning."""
import sys,unittest
from pathlib import Path
from unittest.mock import patch
sys.path[:0]=[str(Path(__file__).resolve().parents[1]/'tools'),str(Path(__file__).parent)]
from aip import compact_designator_cells as C
from aip.common import Refusal
from designator_fixtures import PROFILE,page

class WrappedNotes(unittest.TestCase):
 def test_wrapped_note_stays_on_its_own_point_with_both_source_lines(self):
  for lead in ('AFTER','UNTIL'):
   v=C.read([page(['ZENAA 230000S 0450000W',lead,'sunset','ZENAB 230100S 0450000W'])],PROFILE)
   self.assertEqual(v['stats']['unread_rows'],0);self.assertEqual(v['rows'][0]['notes'],[lead,'sunset']);self.assertEqual(v['rows'][1]['notes'],[]);self.assertEqual(v['stats']['note_lines'],2)
   self.assertEqual([x['text'] for x in v['rows'][0]['source']][-2:],[lead,'sunset'])
 def test_bare_lead_or_unread_uppercase_label_stays_counted(self):
  for lead in ('AFTER','UNTIL'):
   v=C.read([page(['ZENAA 230000S 0450000W',lead,'ZENAB 230100S 0450000W'])],PROFILE);self.assertEqual(v['stats']['unread_rows'],1);self.assertEqual(v['rows'][0]['notes'],[])
 def test_damaged_coordinate_operand_cannot_become_prose(self):
  for operand in ['sunset N23°00\'00" E030°00\'00"','sunset 230100S 0450000W']:
   with self.assertRaises(Refusal):C.read([page(['ZENAA 230000S 0450000W','AFTER',operand])],PROFILE)
 def test_wrapped_note_uses_the_same_exact_joined_note_bound(self):
  source=page(['ZENAA 230000S 0450000W','AFTER','sunset']);n=len('AFTER sunset')
  with patch.object(C,'MAX_NOTE_CHARS',n):self.assertEqual(C.read([source],PROFILE)['rows'][0]['notes'],['AFTER','sunset'])
  with patch.object(C,'MAX_NOTE_CHARS',n-1):
   with self.assertRaises(Refusal):C.read([source],PROFILE)

if __name__=='__main__':unittest.main()
