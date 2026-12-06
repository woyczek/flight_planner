"""Invented printed-distance legs, source joins and resource limits."""
import ast,json,sys,unittest
from pathlib import Path
from unittest.mock import patch
sys.path[:0]=[str(Path(__file__).resolve().parents[1]/'tools'),str(Path(__file__).parent)]
import aip45_routes as R
from aip_fact_encoding import encoded
from aip45_route_fixtures import document,route,point,leg,members

class Routes(unittest.TestCase):
    def read(self,text=None):return R.read(document(members() if text is None else text))
    def test_exact_envelope_and_readable_leg(self):
        d=self.read();self.assertEqual(set(d),{'schema','source','segments','rejected','stats'});s=d['segments'][0];self.assertEqual(set(s),{'mid','route','a','b','nm','tracks','lower','upper','direction','sourceValues','source','requiresReview','unread'});self.assertEqual(s['route']['name'],'Z1');self.assertEqual(s['nm'],6);self.assertEqual((s['a']['lat'],s['b']['lat']),(52,52.1));self.assertEqual((s['lower']['feet'],s['upper']['feet']),(10000,20000));self.assertTrue(all(type(v)is int for v in d['stats'].values()))
    def test_true_magnetic_and_reverse_fields_stay_distinct(self):
        s=self.read()['segments'][0];self.assertEqual(s['tracks']['valTrueTrack'],0);self.assertEqual(s['tracks']['valMagTrack'],358);self.assertIsNone(s['tracks']['valReversMagTrack'])
    def test_b_level_is_not_bidirectional_permission(self):
        s=self.read()['segments'][0];self.assertEqual(s['sourceValues']['codeLvl'],'B');self.assertIsNone(s['direction']);self.assertIn('direction-unpublished',s['unread'])
    def test_all_supported_endpoint_classes_join_by_type_and_mid(self):
        for kind in ('Dpn','Vor','Dme','Ndb'):
            d=self.read(route()+point(kind=kind)+point(3,'ZAAAC','520600N',kind=kind)+leg(kind=kind));self.assertEqual(len(d['segments']),1);self.assertEqual(d['segments'][0]['a']['kind'],kind)
    def test_missing_definition_rejects_leg_not_computed_distance_fallback(self):
        d=self.read(route()+point()+leg());self.assertEqual(d['rejected'][0]['reason'],'missing-definition');self.assertFalse(d['segments'])
    def test_missing_middle_point_never_creates_a_bridge(self):
        d=self.read(route()+point()+point(4,'ZAAAD','521200N')+leg()+leg(11,a_id=3,b_id=4,a_name='ZAAAC',b_name='ZAAAD',a_lat='520600N',b_lat='521200N'));self.assertFalse(d['segments']);self.assertEqual(len(d['rejected']),2)
    def test_equal_name_different_mid_does_not_supply_missing_definition(self):
        d=self.read(route()+point(4)+point(3,'ZAAAC','520600N')+leg());self.assertEqual(d['rejected'][0]['reason'],'missing-definition')
    def test_route_label_location_and_endpoint_coordinate_must_agree(self):
        for text in [members().replace('<RteUid mid="1"><txtDesig>Z1','<RteUid mid="1"><txtDesig>Z2',1),members().replace('ZZ-ZZ','OTHER',1),route()+point(latitude='520001N')+point(3,'ZAAAC','520600N')+leg()]:
            self.assertEqual(self.read(text)['rejected'][0]['reason'],'bad-reference')
    def test_definition_duplicates_poison_all_references(self):
        self.assertEqual(self.read(members()+point())['rejected'][0]['reason'],'duplicate-definition')
        self.assertEqual(self.read(members()+route())['rejected'][0]['reason'],'duplicate-definition')
    def test_duplicate_segment_late_in_source_poison_all_occurrences(self):
        d=self.read(members()+'<!--'+'x'*131000+'-->'+leg());self.assertFalse(d['segments']);self.assertEqual([r['reason'] for r in d['rejected']],['duplicate-segment']*2)
    def test_ambiguous_second_segment_uid_cannot_hide_a_duplicate(self):
        bad=leg(11).replace('</RsgUid>','</RsgUid><RsgUid mid="10"/>');d=self.read(members()+bad);self.assertFalse(d['segments']);self.assertEqual(d['rejected'][0]['reason'],'duplicate-segment')
    def test_unqualified_or_invalid_endpoint_is_rejected(self):
        for p,reason in [(point(datum='ED50'),'unsupported-datum'),(point(latitude='910000N'),'bad-coordinate'),(point(longitude='1810000E'),'bad-coordinate')]:
            self.assertEqual(self.read(route()+p+point(3,'ZAAAC','520600N')+leg())['rejected'][0]['reason'],reason)
    def test_coordinate_precision_is_not_rounded_for_identity_matching(self):
        p=point(latitude='520000.000001N');self.assertEqual(self.read(route()+p+point(3,'ZAAAC','520600N')+leg())['rejected'][0]['reason'],'bad-reference')
        p=point(latitude='520000.0N');self.assertEqual(len(self.read(route()+p+point(3,'ZAAAC','520600N')+leg())['segments']),1)
    def test_published_distance_must_exist_be_finite_positive_and_nm(self):
        for value in ('0','-1','NaN','999999999',''):
            self.assertEqual(self.read(route()+point()+point(3,'ZAAAC','520600N')+leg(nm=value))['rejected'][0]['reason'],'bad-values')
        self.assertEqual(self.read(members().replace('<uomDist>NM','<uomDist>KM'))['rejected'][0]['reason'],'bad-values')
    def test_distance_concordance_has_positive_and_negative_pairs(self):
        self.assertEqual(len(self.read()['segments']),1);self.assertEqual(self.read(route()+point()+point(3,'ZAAAC','520600N')+leg(nm='12'))['rejected'][0]['reason'],'distance-mismatch')
        a=(52,11);b=(52.1,11);actual=R.distance(a,b)
        for delta,accepted in [(0.249,True),(0.251,False)]:
            d=self.read(route()+point()+point(3,'ZAAAC','520600N')+leg(nm=format(actual+delta,'.6f')));self.assertEqual(bool(d['segments']),accepted)
    def test_paths_requiring_extra_geometry_are_not_great_circle_shortcuts(self):
        for path in ('CWA','CCA','FNT','RHL'):
            self.assertEqual(self.read(route()+point()+point(3,'ZAAAC','520600N')+leg(extra='<codeTypePath>'+path+'</codeTypePath>'))['rejected'][0]['reason'],'unsupported-path')
    def test_uninterpreted_conditions_stay_in_source_and_no_activation_is_implied(self):
        s=self.read(route()+point()+point(3,'ZAAAC','520600N')+leg(extra='<txtRmk>Invented published conditions apply.</txtRmk>'))['segments'][0];self.assertIn('published conditions',s['sourceValues']['txtRmk']);self.assertTrue(s['requiresReview']);self.assertNotIn('available',s)
    def test_bounds_unknown_reference_and_reversal(self):
        text=members().replace('<codeDistVerLower>STD','<codeDistVerLower>HEI');s=self.read(text)['segments'][0];self.assertIsNone(s['lower']['feet']);self.assertEqual(s['lower']['unread'],'unqualified-reference')
        self.assertEqual(self.read(members().replace('<valDistVerLower>100','<valDistVerLower>300'))['rejected'][0]['reason'],'bad-values')
    def test_bearing_range_is_checked_without_inferred_reverse_track(self):
        self.assertEqual(len(self.read(members().replace('<valTrueTrack>0','<valTrueTrack>360'))['segments']),1)
        self.assertEqual(self.read(members().replace('<valTrueTrack>0','<valTrueTrack>361'))['rejected'][0]['reason'],'bad-values')
    def test_source_order_is_not_an_identity_rule(self):
        self.assertEqual(self.read(leg()+point(3,'ZAAAC','520600N')+point()+route())['segments'],self.read()['segments'])
    def test_actual_definition_20000_and_one_over(self):
        self.assertEqual(self.read(members()+'<Dpn/>'*19997)['stats']['definitions'],20000)
        with self.assertRaises(ValueError):self.read(members()+'<Dpn/>'*19998)
    def test_actual_segment_5000_and_one_over(self):
        prefix=route()+point()+point(3,'ZAAAC','520600N');text=prefix+''.join(leg(i+10) for i in range(5000));offset=0;seen=[]
        while offset is not None:
            part=R.read_part(document(text),offset=offset);seen.extend(s['mid'] for s in part['segments']);offset=part['part']['nextOffset']
        self.assertEqual(len(set(seen)),5000);self.assertEqual(len(seen),5000)
        with self.assertRaises(ValueError):self.read(text+leg(5010))
    def test_exact_json_output_and_one_below(self):
        text=document(members());d=R.read(text);size=len(encoded(d))
        with patch.object(R,'MAX_OUTPUT_CHARS',size):self.assertEqual(R.read(text),d)
        with patch.object(R,'MAX_OUTPUT_CHARS',size-1):
            with self.assertRaises(ValueError):R.read(text)
    def test_input_limit_and_late_xml_failures(self):
        from aip_control_xml import MAX_CHARS
        text=document(members());text=text.replace('</AIXM-Snapshot>','<!--'+'x'*(MAX_CHARS-len(text)-7)+'--></AIXM-Snapshot>');self.assertEqual(len(text),MAX_CHARS);self.assertEqual(len(R.read(text)['segments']),1)
        for bad in (text+' ',document(members())+'<broken','<!DOCTYPE x>'+document(members())):
            with self.assertRaises(ValueError):R.read(bad)
    def test_no_route_data_is_not_a_nil_declaration(self):
        with self.assertRaises(ValueError):self.read(route()+point())
    def test_part_actual_256_then_one_more_and_strict_window(self):
        text=document(route()+point()+point(3,'ZAAAC','520600N')+''.join(leg(i+10) for i in range(257)));a=R.read_part(text);b=R.read_part(text,offset=a['part']['nextOffset']);self.assertEqual(len(a['segments']),256);self.assertEqual(len(b['segments']),1);self.assertIsNone(b['part']['nextOffset'])
        for args in ({'limit':257},{'offset':True},{'offset':-1},{'limit':0},{'offset':258}):
            with self.assertRaises(ValueError):R.read_part(text,**args)
    def test_duplicate_segment_outside_part_is_not_hidden(self):
        text=document(members()+leg());d=R.read_part(text,limit=1);self.assertFalse(d['segments']);self.assertEqual(d['rejected'][0]['reason'],'duplicate-segment')
    def test_part_exact_json_budget_includes_cursor(self):
        text=document(members());d=R.read_part(text);size=len(encoded(d))
        with patch.object(R,'MAX_OUTPUT_CHARS',size):self.assertEqual(R.read_part(text),d)
        with patch.object(R,'MAX_OUTPUT_CHARS',size-1):
            with self.assertRaises(ValueError):R.read_part(text)
    def test_position_rounding_is_marked_and_source_precision_retained(self):
        latitude='520000.123456N';s=self.read(route()+point(latitude=latitude)+point(3,'ZAAAC','520600N')+leg(a_lat=latitude))['segments'][0];self.assertTrue(s['a']['positionRounded']);self.assertEqual(s['a']['latitudeDms'],latitude)
        self.assertFalse(self.read()['segments'][0]['a']['positionRounded'])
    def test_caller_decimal_precision_cannot_change_reader_result(self):
        from decimal import localcontext
        text=document(members());d=R.read(text)
        with localcontext() as context:
            context.prec=4
            self.assertEqual(R.read(text),d)
    def test_identity_width_limits_are_not_relaxed(self):
        text=members().replace('mid="10"','mid="999999999999"');self.assertEqual(len(self.read(text)['segments']),1)
        self.assertEqual(self.read(members().replace('mid="10"','mid="1000000000000"'))['rejected'][0]['reason'],'bad-identity')
    def test_static_invented_fixtures_have_references_and_real_gap_refusal(self):
        folder=Path(__file__).parent/'fixtures/aip45_routes';refs=json.loads((folder/'sources.json').read_text(encoding='utf-8'));self.assertEqual({r['fixture'] for r in refs},{'routes.xml','gap.xml'})
        for row in refs:
            self.assertTrue(row['reference'].startswith('Page inventée, sur le modèle de '));self.assertTrue(row['reference'].endswith("Aucune valeur n'est réelle."));d=R.read((folder/row['fixture']).read_text(encoding='utf-8'));self.assertEqual(bool(d['rejected']),row['fixture']=='gap.xml')
    def test_no_file_network_process_or_dynamic_execution(self):
        tree=ast.parse(Path(R.__file__).read_text(encoding='utf-8-sig'));self.assertFalse(any(isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id in ('open','eval','exec','compile','__import__') for n in ast.walk(tree)))

    def test_source_retention_refuses_before_unbounded_copy(self):
        from aip45_source import SourceBudget
        with patch.object(R,'SourceBudget',lambda:SourceBudget(1)):
            with self.assertRaisesRegex(ValueError,'retained source JSON bound'):R.read(document(members()))
    def test_unknown_million_child_member_refuses_during_preflight(self):
        import aip_control_xml as X
        text=document(members()+'<Other>'+'<x/>'*1000000+'</Other>')
        with patch.object(X.ET,'XMLPullParser',side_effect=AssertionError('tree must not be built')):
            with self.assertRaisesRegex(ValueError,'member node bound'):R.read(text)

if __name__=='__main__':unittest.main()
