"""Invented damaged identifiers, datum declarations and scoped page context."""
import copy,sys,unittest
from pathlib import Path
sys.path[:0]=[str(Path(__file__).resolve().parents[1]/'tools'),str(Path(__file__).resolve().parent)]
from aip import compact_designator_cells as C
from aip.readers import compact_designators as R,indexed_point_sections as I
from aip.common import Refusal
from designator_fixtures import PROFILE,page,name
from indexed_points_fixtures import data
class DesignatorScope(unittest.TestCase):
    def test_damaged_identifiers_with_coordinates_refuse_every_entry(self):
        for ident in ['ZENAA,','• ZENAA','- ZENAA','ZENAAA','ZÉNAA','ZENAA.','(ZENAA)','zenab']:
            source=page(['ZENAB 230100S 0450000W',ident+' 230000S 0450000W'])
            for reader in [C,R]:
                with self.subTest(ident=ident,reader=reader.__name__):
                    with self.assertRaises(Refusal):reader.read([source],PROFILE)
    def test_damaged_name_cannot_hide_a_cross_document_conflict(self):
        source=data('interleaved');texts,profile,native=source['texts'],source['profile'],source['native']
        # The point list is the final source member; damage its name, not geometry.
        texts[-1]=texts[-1].replace('450000N','450030N');self.assertEqual(I.read(texts,profile,native=native)['segments'],[])
        text=texts[-1];line=next(v for v in text.splitlines() if v.startswith('ABCDE '));texts[-1]=text.replace(line,line.replace('ABCDE ','ABCDE, ',1))
        with self.assertRaises(Refusal):I.read(texts,profile,native=native)
    def test_explicit_non_wgs84_and_unknown_datum_forms_refuse(self):
        for decl in ['Datum: ED50','GEODETIC DATUM: ED50','geodetic datum: NAD83','Datum NAD83']:
            source=page().replace('model contextual note',decl)
            for reader in [C,R]:
                with self.subTest(decl=decl):
                    with self.assertRaises(Refusal):reader.read([source],PROFILE)
    def test_explicit_wgs84_datum_forms_are_read(self):
        for decl in ['Datum: WGS84','GEODETIC DATUM: WGS84','Datum: WGS 84']:
            self.assertEqual(len(R.read([page().replace('model contextual note',decl)],PROFILE)['points']),2)
    def test_uppercase_and_datum_prose_notes_stay_source(self):
        for note in ['BELOW the model boundary only','BELOW 5000 model feet','BELOW','Datum details are retained as a model note']:
            v=R.read([page(['ZENAA 230000S 0450000W',note,'ZENAB 230100S 0450000W'])],PROFILE);self.assertEqual(len(v['points']),2);self.assertIn(note,v['points'][0]['remarks'])
    def test_repeated_title_and_prelude_before_next_columns_are_context(self):
        second=page(['ZENAC 230000S 0450000W'],number=2).replace('Kódové\n','ENR 4.4 NAME-CODE DESIGNATORS FOR SIGNIFICANT\nPOINTS\nmodel repeated prelude\nKódové\n')
        v=R.read([page(),second],PROFILE);self.assertEqual(len(v['points']),3);self.assertIn('model repeated prelude',next(p for p in v['points'] if p['id']=='ZENAC')['remarks'])
    def test_context_is_scoped_to_occurrence_pages(self):
        sources=[page([name(i*40+j)+' 230000S 0450000W' for j in range(40)],number=i+1,style='short').replace('REP COORD','model page context '+str(i+1)+' '+('x'*300)+'\nREP COORD') for i in range(41)]
        v=R.read(sources,PROFILE);self.assertEqual(len(v['points']),1640);self.assertIn('model page context 1 ',v['points'][0]['remarks']);self.assertNotIn('model page context 41 ',v['points'][0]['remarks'])
    def test_different_page_duplicate_keeps_both_relevant_contexts(self):
        sources=[page(number=i,style='short').replace('REP COORD','model page context '+str(i)+'\nREP COORD') for i in [1,2]];v=R.read(sources,PROFILE);self.assertIn('model page context 1',v['points'][0]['remarks']);self.assertIn('model page context 2',v['points'][0]['remarks'])
    def test_unicode_separators_refuse_before_split(self):
        for c in ['\u2028','\u2029']:
            with self.assertRaises(Refusal):R.read([page()+c],PROFILE)
if __name__=='__main__':unittest.main()
