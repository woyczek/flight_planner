"""Invented unresolved datum references, split values and ambiguous point names."""
import sys,unittest
from pathlib import Path
sys.path[:0]=[str(Path(__file__).resolve().parents[1]/'tools'),str(Path(__file__).resolve().parent)]
from aip import compact_designator_cells as C
from aip.readers import compact_designators as R,indexed_point_sections as I
from aip.common import Refusal
from designator_fixtures import PROFILE,page
from indexed_points_fixtures import data
class DatumReferenceBounds(unittest.TestCase):
    def test_external_reference_named_or_unnamed_refuses(self):
        for value in ['Datum: see GEN 2.1 Pulkovo 1942','Datum: see GEN 2.1, local datum','Datum: refer to GEN 2.1 for Potsdam','Datum: see GEN 2.1']:
            for reader in [C,R]:
                with self.subTest(value=value):
                    with self.assertRaises(Refusal):reader.read([page().replace('model contextual note',value)],PROFILE)
    def test_uppercase_after_and_until_are_counted(self):
        for value in ['AFTER see below','UNTIL']:
            source=[page(['ZENAA 230000S 0450000W',value,'ZENAB 230100S 0450000W'])];raw=C.read(source,PROFILE);self.assertEqual(raw['stats']['unread_rows'],1);self.assertIn(value,[r['text'] for r in raw['context']]);self.assertNotIn(value,raw['rows'][0]['notes']);self.assertEqual(R.read(source,PROFILE)['stats']['unread_rows'],1)
    def test_ambiguous_names_cannot_feed_collection(self):
        for value in ['AFTER see below','UNTIL']:
            d=data();d['texts'][-1]=d['texts'][-1].replace('FGHIJ 450100N',value+'\nFGHIJ 450100N')
            with self.assertRaises(Refusal):I.read(d['texts'],d['profile'],native=d['native'])
    def test_split_foreign_datum_refuses_without_profile_override(self):
        for value in ['ED50','ED 50','Pulkovo 1942','Potsdam','see GEN 2.1']:
            for reader in [C,R]:
                with self.subTest(value=value):
                    with self.assertRaises(Refusal):reader.read([page().replace('model contextual note','Datum:\n'+value)],PROFILE)
    def test_split_wgs84_positive_and_bare_label_before_point(self):
        source=page().replace('model contextual note','Datum:\nWGS 84');self.assertEqual(C.read([source],PROFILE)['printedDatum'],'WGS84');self.assertEqual(len(R.read([source],PROFILE)['points']),2)
        self.assertEqual(len(R.read([page(['ZENAA 230000S 0450000W','Datum:','ZENAB 230100S 0450000W'])],PROFILE)['points']),2)
    def test_below_condition_still_stays_on_its_point(self):
        raw=C.read([page(['ZENAA 230000S 0450000W','BELOW a model level','ZENAB 230100S 0450000W'])],PROFILE);self.assertEqual(raw['stats']['unread_rows'],0);self.assertIn('BELOW a model level',raw['rows'][0]['notes'])
if __name__=='__main__':unittest.main()
