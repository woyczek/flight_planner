"""Invented complete coordinates, explicit quotes and closed datum references."""
import sys,unittest
from pathlib import Path
sys.path[:0]=[str(Path(__file__).resolve().parents[1]/'tools'),str(Path(__file__).resolve().parent)]
from aip import compact_designator_cells as C
from aip.readers import compact_designators as R,indexed_point_sections as I
from aip.common import Refusal
from aip_fact_encoding import encoded
from designator_fixtures import PROFILE,page,name
from indexed_points_fixtures import data
BAD=['QAAA8','QAAAb8','QA AAB','QAAAB/QAAAC','[QAAAB]*','Q.AAAB','1. QAAAB','QAAAB-','QAAAB*','Q']
DATUMS=['Datum reference:','Datum information:','Datum ref:','Datum details: ED50','Datum: see ED50','Datum: is ED50','Datum: reference ED50','Datum described: ED50','GEODETIC DATUM: REF ED50','Reference datum: ED50','Geodetic reference datum: ED50','Coordinates (ED 50)','Datum of ED-50','Datum: reference NAD27','Datum of WGS72']
class CompleteCoordinates(unittest.TestCase):
    def test_complete_unread_coordinates_never_become_prior_usage(self):
        rows=[n+' 230000N 0300000E' for n in BAD]+['QAAAB230000N 0300000E','(100100N 0200000E)']
        for row in rows:
            for reader in [C,R]:
                with self.subTest(row=row,reader=reader.__name__):
                    with self.assertRaises(Refusal):reader.read([page(['ZENAA 230000S 0450000W',row,'ZENAB 230100S 0450000W'])],PROFILE)
    def test_complete_damaged_row_cannot_bypass_collection_conflict(self):
        for label in BAD:
            d=data();line=next(v for v in d['texts'][-1].splitlines() if v.startswith('ABCDE '));d['texts'][-1]=d['texts'][-1].replace(line,label+' 450030N 0100000E')
            with self.assertRaises(Refusal):I.read(d['texts'],d['profile'],native=d['native'])
    def test_foreign_or_unresolved_nested_datum_references_refuse(self):
        for value in DATUMS:
            for reader in [C,R]:
                with self.subTest(value=value):
                    with self.assertRaises(Refusal):reader.read([page().replace('model contextual note',value)],PROFILE)
    def test_datum_and_numeric_prose_remain_readable(self):
        for value in ['Datum of a model coordinate table','Datum used is WGS84','Datum:','Above 100000 ft','Item 123456.','Area N 45']:
            v=R.read([page(['ZENAA 230000S 0450000W',value,'ZENAB 230100S 0450000W'])],PROFILE);self.assertEqual(len(v['points']),2);self.assertEqual(v['stats']['unread_rows'],0);self.assertIn(value,v['points'][0]['remarks'])
    def test_coordinate_quotes_stay_notes_but_external_datum_refuses(self):
        for value in ['Note cites 230000N 0300000E as an invented example.','Datum: see GEN 2.1']:
            source=[page(['ZENAA 230000S 0450000W',value,'ZENAB 230100S 0450000W'])]
            if value=='Datum: see GEN 2.1':
                with self.assertRaises(Refusal):C.read(source,PROFILE)
            else:
                v=C.read(source,PROFILE);self.assertIn(value,v['rows'][0]['notes']);self.assertEqual(v['stats']['unread_rows'],0)
    def test_900_points_and_45_condition_notes_do_not_duplicate_page_context(self):
        body=[]
        for i in range(900):
            body.append(name(i)+' 230000S 0450000W')
            if i%20==0:body.append('BELOW '+('x'*393))
        text=[page(body,style='short')];v=R.read(text,PROFILE);raw=C.read(text,PROFILE);self.assertEqual(len(v['points']),900);self.assertEqual(v['stats']['unread_rows'],0);self.assertEqual(raw['stats']['note_lines'],45);self.assertLess(len(encoded(v)),1000000);self.assertNotIn('BELOW',[r['text'].split()[0] for r in raw['context']])
    def test_same_notes_do_not_block_a_collection(self):
        d=data();d['texts'][-1]=d['texts'][-1].replace('FGHIJ 450100N','BELOW a model condition\nFGHIJ 450100N');v=I.read(d['texts'],d['profile'],native=d['native']);self.assertEqual(len(v['segments']),1);self.assertEqual(v['stats']['point_unread_rows'],0)
if __name__=='__main__':unittest.main()
