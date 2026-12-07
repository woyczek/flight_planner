"""Invented independent published boundary parts, never a polygon union."""
import sys,unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import aip_control_volumes as R
from aip_fact_encoding import encoded
from control_volume_fixtures import document,volume,boundary,vertex,vertices

class PublishedParts(unittest.TestCase):
    def read(self,parts):return R.read(document(volume()+parts))
    def test_bad_second_part_refuses_whole_volume_without_removing_evidence(self):
        d=self.read(boundary()+boundary(boundary_id=2,body=vertex(kind='FNT')+vertices()));self.assertFalse(d['volumes']);r=d['rejected'][0];self.assertEqual(r['reason'],'unresolved-boundary');self.assertEqual(len(r['volume']['boundaries']),2);self.assertIn('unresolvedSource',r['volume']['boundaries'][1])
    def test_source_order_is_not_sorted_or_joined(self):
        a=boundary(boundary_id=30);b=boundary(boundary_id=20,body=vertices().replace('0110000E','0130000E'));d=self.read(b+a);v=d['volumes'][0];self.assertEqual([p['id'] for p in v['boundaries']],['20','30']);self.assertEqual(v['boundaries'][0]['vertices'][0]['longitudeDms'],'0130000E');self.assertNotIn('rings',v)
    def test_duplicate_part_ids_poison_all_parts(self):
        d=self.read(boundary(boundary_id=2)+boundary(boundary_id=2));self.assertFalse(d['volumes']);self.assertEqual(d['rejected'][0]['reason'],'duplicate-identity');self.assertEqual(len(d['rejected'][0]['volume']['boundaries']),2)
    def test_second_part_reference_must_match_exact_code(self):
        d=self.read(boundary()+boundary(boundary_id=2,code='ZZOTHER'));self.assertFalse(d['volumes']);self.assertEqual(d['rejected'][0]['reason'],'bad-reference')
    def test_bad_datum_or_unknown_instruction_in_any_part_refuses_volume(self):
        for bad,reason in ((vertex(datum='ED50'),'unsupported-datum'),(vertex(extra='<unknown>Invented</unknown>'),'unsupported-field')):
            for parts in (boundary()+boundary(boundary_id=2,body=bad+vertices()),boundary(boundary_id=2,body=bad+vertices())+boundary()):
                d=self.read(parts);self.assertFalse(d['volumes']);self.assertEqual(d['rejected'][0]['reason'],reason)
    def test_exact_multipart_output_budget_and_one_below(self):
        text=document(volume()+boundary()+boundary(boundary_id=2));expected=R.read(text);size=len(encoded(expected))
        with patch.object(R,'MAX_OUTPUT_CHARS',size):self.assertEqual(R.read(text),expected)
        with patch.object(R,'MAX_OUTPUT_CHARS',size-1):
            with self.assertRaises(ValueError):R.read(text)
    def test_valid_parts_do_not_hide_bad_metadata_or_other_volumes(self):
        text=volume().replace('<codeWorkHr>HX','<codeWorkHr>H99')+boundary()+boundary(boundary_id=2)+volume(2)+boundary(2,boundary_id=3);d=R.read(document(text));self.assertEqual(d['rejected'][0]['reason'],'bad-values');self.assertEqual(d['volumes'][0]['mid'],'2');self.assertEqual(len(d['rejected'][0]['volume']['boundaries']),2)

if __name__=='__main__':unittest.main()
