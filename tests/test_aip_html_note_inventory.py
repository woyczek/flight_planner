"""Invented nested ENR note scopes; no actual source values or pages."""
from pathlib import Path
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
sys.path.insert(0,str(Path(__file__).resolve().parent))
from test_airnav_directions import page
import airnav_eaip as A
import aip_html_note_inventory as R


def footer(p,value):
    a,b=p.rsplit('</tbody>',1)
    return a+'</tbody><tfoot><tr><td><p class="Route-segment-remark">'+value+'</p></td></tr></tfoot>'+b


class NoteInventory(unittest.TestCase):
    def one(self,p):
        r=R.read(p,A.point_id);self.assertEqual(r['warnings'],[]);self.assertEqual(r['counts']['physicalLegRows'],1);return r['routes'][0]['segments'][0]
    def test_all_references_keep_column_and_source_evidence(self):
        p=page();before=A.parse_enr33(p);s=self.one(p);self.assertEqual(s['endpoints'][0]['id'],'TSD');self.assertEqual(s['nominalDirectionFields']['dir'],'F')
        kinds={n['kind'] for n in s['notes']};self.assertTrue({'controlling-unit','highest-usable-level','compass-qualification','availability-framework','continuation-reference'}<=kinds)
        self.assertTrue(all('column' in n and 'sourceCell' in n and 'texts' in n for n in s['notes']));self.assertEqual(A.parse_enr33(p),before);self.assertTrue(s['reviewRequired'])
    def test_conditional_military_activity_is_not_availability_true(self):
        value=R.classify('Route Available Subject to MILITARY ACTIVITY');self.assertEqual(value['condition'],'military-activity');self.assertIsNone(value['available']);self.assertTrue(value['reviewRequired'])
        self.assertEqual(R.classify('Route Available Subject to MILITARY ACTIVITY unless approved')['kind'],'uninterpreted-note')
    def test_cdr_reference_keeps_named_portion_without_following_link(self):
        value=R.classify('For CDR conditions for that portion of the Z999 contained within the FICTIONAL FIR. Please see ZZ AIP for information ENR 3.2')
        self.assertEqual(value['kind'],'conditional-availability-reference');self.assertEqual(value['route'],'Z999');self.assertEqual(value['publishedAirspace'],'FICTIONAL FIR');self.assertIsNone(value['available'])
    def test_compass_qualifications_never_guess_flow_or_series(self):
        value=R.classify('Westbound Only');self.assertEqual(value['publishedDirection'],'westbound');self.assertNotIn('dir',value);self.assertTrue(value['reviewRequired'])
        value=R.classify('Segment FABLE/AXOPA available for Westbound traffic Only');self.assertEqual((value['publishedFrom'],value['publishedTo']),('FABLE','AXOPA'))
    def test_radio_channel_and_explicit_unit_kept_as_printed(self):
        value=R.classify('FABLE Control 123.455');self.assertEqual(value['publishedChannel'],'123.455');self.assertIsNone(value['printedUnit'])
        self.assertEqual(R.classify('FABLE Control 123.455 MHz')['printedUnit'],'MHz')
    def test_footer_note_must_be_referenced_in_its_table(self):
        p=footer(page(),'(9) Route Available Subject to MILITARY ACTIVITY')
        s=self.one(p);self.assertFalse(any(n['reference']=='9' for n in s['notes']))
        r=R.read(p,A.point_id);self.assertTrue(any('MILITARY' in t for t in r['routes'][0]['footerDefinitions']))
    def test_conflicting_footer_and_inline_title_stay_explicit(self):
        p=footer(page(),'(5) Southbound Only')
        s=self.one(p);n=next(n for n in s['notes'] if n['reference']=='5');self.assertEqual(n['kind'],'ambiguous-or-unresolved-reference');self.assertEqual(len(n['texts']),2)
    def test_definitions_and_conditions_do_not_leak_between_routes(self):
        p=page()+page().replace('Z999','Y998').replace('Northbound Only','Southbound Only');r=R.read(p,A.point_id)
        self.assertEqual([next(n['publishedDirection'] for n in t['segments'][0]['notes'] if n['kind']=='compass-qualification') for t in r['routes']],['northbound','southbound'])
    def test_hidden_notes_are_not_published_conditions(self):
        extra='<p class="deleted"><acronym title="Route Available Subject to MILITARY ACTIVITY">(7)</acronym></p>'
        p=page().replace('<p id="ENR322023113010184301200167"',extra+'<p id="ENR322023113010184301200167"')
        s=self.one(p);self.assertFalse(any(n['reference']=='7' for n in s['notes']))
    def test_unresolved_reference_and_input_bounds(self):
        p=page().replace('Northbound Only ','');s=self.one(p);self.assertTrue(s['unreadReferences'])
        for p in (None,' '*8000001):self.assertTrue(R.read(p,A.point_id)['warnings'])
    def test_unbound_endpoints_remain_unbound(self):
        p=page().replace('512345.6N','missing');s=self.one(p);self.assertIsNone(s['endpoints']);self.assertTrue(s['reviewRequired'])


if __name__=='__main__':unittest.main()
