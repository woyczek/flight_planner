"""Invented noncanonical point rows and closed datum/reference wording."""
import sys,unittest
from pathlib import Path
sys.path[:0]=[str(Path(__file__).resolve().parents[1]/'tools'),str(Path(__file__).resolve().parent)]
from aip import compact_designator_cells as C
from aip.readers import compact_designators as R,indexed_point_sections as I
from aip.common import Refusal
from designator_fixtures import PROFILE,page,name
from indexed_points_fixtures import data
from unittest.mock import patch
from aip_fact_encoding import encoded
VALUES=['23 00 00S 045 00 00W','23000S 0450000W','S230000 W0450000','23°00′00S 045°00′00W','','unread']
class PointRows(unittest.TestCase):
    def test_noncanonical_whole_id_rows_are_counted_and_retained(self):
        for value in VALUES:
            text=page(['ZENAA 230000S 0450000W',('ZENAC '+value).strip(),'ZENAB 230100S 0450000W'])
            with self.subTest(value=value):
                if value=='23000S 0450000W':
                    # A complete longitude outside a readable row now fails closed.
                    for reader in [C,R]:
                        with self.assertRaises(Refusal):reader.read([text],PROFILE)
                else:
                    raw=C.read([text],PROFILE);v=R.read([text],PROFILE);self.assertEqual(raw['stats']['unread_rows'],1);self.assertEqual(v['stats']['unread_rows'],1);self.assertEqual({p['id'] for p in v['points']},{'ZENAA','ZENAB'});self.assertTrue(any(r['text'].startswith('ZENAC') for r in raw['context']))
    def test_initial_unknown_point_is_counted_instead_of_silent_prelude(self):
        raw=C.read([page(['ZENAA unknown','ZENAB 230000S 0450000W'])],PROFILE);self.assertEqual(raw['stats']['unread_rows'],1);self.assertEqual([r['id'] for r in raw['rows']],['ZENAB']);self.assertIn('ZENAA unknown',[r['text'] for r in raw['context']])
    def test_unread_point_cannot_hide_a_collection_conflict(self):
        for value in VALUES:
            d=data();line=next(v for v in d['texts'][-1].splitlines() if v.startswith('ABCDE '));d['texts'][-1]=d['texts'][-1].replace(line,('ABCDE '+value).strip())
            with self.subTest(value=value):
                with self.assertRaises(Refusal):I.read(d['texts'],d['profile'],native=d['native'])
    def test_coordinate_quotes_remain_source_and_external_datum_refuses(self):
        for line in ['Note cites 230000S 0450000W as an invented example.','Datum: see GEN 2.1','Datum information']:
            text=page(['ZENAA 230000S 0450000W',line,'ZENAB 230100S 0450000W'])
            if line=='Datum: see GEN 2.1':
                for reader in [C,R]:
                    with self.assertRaises(Refusal):reader.read([text],PROFILE)
            else:
                raw=C.read([text],PROFILE);self.assertEqual(raw['stats']['unread_rows'],0);self.assertIn(line,R.read([text],PROFILE)['points'][0]['remarks'])
    def test_spaced_and_named_foreign_datums_refuse(self):
        for datum in ['Datum ED 50','Datum NAD 83','Datum - ED50','Datum European 1950','GEODETIC DATUM: NAD 83']:
            for reader in [C,R]:
                with self.subTest(datum=datum):
                    with self.assertRaises(Refusal):reader.read([page().replace('model contextual note',datum)],PROFILE)
    def test_spaced_wgs84_is_a_positive_declaration(self):
        raw=C.read([page().replace('model contextual note','Datum: WGS 84')],PROFILE);self.assertEqual(raw['printedDatum'],'WGS84')
    def test_uppercase_condition_prose_stays_on_its_point(self):
        raw=C.read([page(['ZENAA 230000S 0450000W','BELOW','ZENAB 230100S 0450000W'])],PROFILE);self.assertEqual(raw['stats']['unread_rows'],0);self.assertIn('BELOW',raw['rows'][0]['notes']);self.assertNotIn('BELOW',[r['text'] for r in raw['context']])
    def test_unread_rows_share_the_actual_10000_object_limit(self):
        source=[page([name(i)+' unknown' for i in range(start,start+5000)],number=start//5000+1,style='short') for start in [0,5000]];v=C.read(source,PROFILE);self.assertEqual(v['stats']['unread_rows'],10000);self.assertEqual(v['rows'],[]);source[-1]=source[-1].replace('6 JUN 30',name(10000)+' unknown\n6 JUN 30')
        with self.assertRaises(Refusal):C.read(source,PROFILE)
    def test_counted_context_obeys_exact_output_budget(self):
        text=[page(['ZENAA 230000S 0450000W','ZENAC unknown'])];v=C.read(text,PROFILE);n=len(encoded(v))
        with patch.object(C,'MAX_OUTPUT_CHARS',n):self.assertEqual(C.read(text,PROFILE),v)
        with patch.object(C,'MAX_OUTPUT_CHARS',n-1):
            with self.assertRaises(Refusal):C.read(text,PROFILE)
if __name__=='__main__':unittest.main()
