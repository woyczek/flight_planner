"""Invented condition notes: real object count, note capacity and JSON capacity."""
import sys,unittest
from pathlib import Path
from unittest.mock import patch
sys.path[:0]=[str(Path(__file__).resolve().parents[1]/'tools'),str(Path(__file__).resolve().parent)]
from aip import compact_designator_cells as C
from aip.readers import compact_designators as R
from aip.common import Refusal
from aip_fact_encoding import encoded
from designator_fixtures import PROFILE,page,name

class ConditionNoteBounds(unittest.TestCase):
    def test_900_points_and_45_after_until_notes_stay_local(self):
        for lead in ['AFTER','UNTIL']:
            body=[]
            for i in range(900):
                body.append(name(i)+' 230000S 0450000W')
                if i%20==0:body.append(lead+' '+('x'*(399-len(lead))))
            source=[page(body,style='short')];raw=C.read(source,PROFILE);value=R.read(source,PROFILE)
            self.assertEqual(len(value['points']),900);self.assertEqual(raw['stats']['unread_rows'],0);self.assertEqual(raw['stats']['note_lines'],45)
            self.assertEqual(sum(bool(p['notes']) for p in raw['rows']),45)
            self.assertFalse(any(r['text'].startswith(lead+' ') for r in raw['context']))
            self.assertLess(len(encoded(value)),1000000)
            size=len(encoded(value))
            with patch.object(R,'MAX_OUTPUT_CHARS',size):self.assertEqual(R.read(source,PROFILE),value)
            with patch.object(R,'MAX_OUTPUT_CHARS',size-1):
                with self.assertRaises(Refusal):R.read(source,PROFILE)
    def test_joined_note_at_16000_characters_and_one_over(self):
        for lead in ['AFTER','UNTIL']:
            notes=[lead+' '+('x'*(399-len(lead)))];remaining=16000-len(notes[0])
            while remaining:
                count=min(400,remaining-1);notes.append('x'*count);remaining-=count+1
            self.assertEqual(len(' '.join(notes)),16000)
            source=[page(['ZENAA 230000S 0450000W']+notes+['ZENAB 230100S 0450000W'])]
            raw=C.read(source,PROFILE);self.assertEqual(len(' '.join(raw['rows'][0]['notes'])),16000);self.assertEqual(len(R.read(source,PROFILE)['points']),2)
            notes[-1]+='x'
            with self.assertRaisesRegex(Refusal,'note bound'):C.read([page(['ZENAA 230000S 0450000W']+notes+['ZENAB 230100S 0450000W'])],PROFILE)

if __name__=='__main__':unittest.main()
