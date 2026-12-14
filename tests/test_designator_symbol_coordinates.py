"""Invented symbol DMS barriers and explicit punctuation-separated datums."""
import copy,sys,unittest
from pathlib import Path
sys.path[:0]=[str(Path(__file__).resolve().parents[1]/'tools'),str(Path(__file__).resolve().parent)]
from aip import compact_designator_cells as C
from aip.readers import compact_designators as R,indexed_point_sections as I
from aip.common import Refusal
from designator_fixtures import PROFILE,page
from indexed_points_fixtures import data
NAMES=['QAAAB'+c for c in ',;:.)*']+['(QAAAB)','[QAAAB]']
DMS='23°00\'00"N 030°00\'00"E'
BODY=['ZENAA 230000S 0450000W','ZENAB 230100S 0450000W']
class SymbolCoordinateGuards(unittest.TestCase):
    def test_punctuated_names_with_symbol_coordinates_refuse_raw_and_canonical(self):
        for name in NAMES:
            source=[page([BODY[0],name+' '+DMS,BODY[1]])]
            for reader in [C,R]:
                with self.subTest(name=name,reader=reader.__name__):
                    with self.assertRaises(Refusal):reader.read(source,PROFILE)
    def test_symbol_coordinate_cannot_hide_a_collection_contradiction(self):
        for name in NAMES:
            d=data();line=next(v for v in d['texts'][-1].splitlines() if v.startswith('ABCDE '))
            d['texts'][-1]=d['texts'][-1].replace(line,name.replace('QAAAB','ABCDE')+' 45°00\'30"N 010°00\'00"E')
            with self.subTest(name=name):
                with self.assertRaises(Refusal):I.read(d['texts'],d['profile'],native=d['native'])
    def test_comma_and_equals_datums_cannot_use_profile_default(self):
        for label in ['Datum, ED50','Datum=ED50']:
            for source in [[page(BODY).replace('model contextual note',label)],[page(BODY,datum='WGS84'),page([BODY[0],label,BODY[1]],number=2)]]:
                for reader in [C,R]:
                    with self.subTest(label=label,reader=reader.__name__):
                        with self.assertRaises(Refusal):reader.read(source,PROFILE)
    def test_wgs84_with_same_separators_is_explicit_and_positions_agree(self):
        p=copy.deepcopy(PROFILE);p['layout'].pop('coordinateDatum');p['layout'].pop('datumReference')
        for label in ['Datum, WGS84','Datum=WGS84']:
            source=[page(BODY).replace('model contextual note',label)]
            self.assertEqual(C.read(source,p)['printedDatum'],'WGS84');v=R.read(source,p);self.assertEqual([(x['lat'],x['lon']) for x in v['points']],[(-23.0,-45.0),(-23.016667,-45.0)])
    def test_whole_name_symbol_row_remains_counted_without_invented_position(self):
        text='QAAAB '+DMS;source=[page([BODY[0],text,BODY[1]])]
        for reader in [C,R]:
            value=reader.read(source,PROFILE);self.assertEqual(value['stats']['unread_rows'],1)
        raw=C.read(source,PROFILE);self.assertIn(text,[r['text'] for r in raw['context']]);self.assertEqual({p['id'] for p in R.read(source,PROFILE)['points']},{'ZENAA','ZENAB'})
    def test_whole_symbol_row_in_all_positions_is_counted_without_a_position(self):
        for symbolic in ['QAAAB '+DMS,'QAAAB 23º00′00″N 030º00′00″E','QAAAB 23°00\'N']:
            for rows in [[symbolic,*BODY],[BODY[0],symbolic,BODY[1]],[*BODY,symbolic]]:
                for reader in [C,R]:
                    result=reader.read([page(rows)],PROFILE);self.assertEqual(result['stats']['unread_rows'],1)
                    if reader is R:self.assertEqual({x['id'] for x in result['points']},{'ZENAA','ZENAB'})

    def test_explicit_quoted_symbol_coordinates_stay_source_notes(self):
        for lead in ['Note cites','Remark cites','Example cites','See note']:
            text=lead+' QAAAB, '+DMS;source=[page([BODY[0],text,BODY[1]])]
            raw=C.read(source,PROFILE);v=R.read(source,PROFILE);self.assertEqual(raw['stats']['unread_rows'],0);self.assertIn(text,raw['rows'][0]['notes']);self.assertEqual([(p['lat'],p['lon']) for p in v['points']],[(-23.0,-45.0),(-23.016667,-45.0)])

if __name__=='__main__':unittest.main()
