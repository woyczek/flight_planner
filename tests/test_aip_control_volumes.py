"""Invented boundary refusals, exact identity links and bounded XML input."""
import ast,json,sys,unittest
from pathlib import Path
from unittest.mock import patch
sys.path[:0]=[str(Path(__file__).resolve().parents[1]/'tools'),str(Path(__file__).parent)]
import aip_control_volumes as R
import aip_control_xml as X
from aip_fact_encoding import encoded
from control_volume_fixtures import document,volume,boundary,vertices,vertex,uid

class ControlVolumes(unittest.TestCase):
    def read(self,members=None):return R.read(document(members))
    def test_exact_envelope_and_literal_control_instructions(self):
        d=self.read();self.assertEqual(set(d),{'schema','source','volumes','rejected','stats'});self.assertEqual(d['schema'],1);v=d['volumes'][0];self.assertEqual(v['code'],'ZZSECTOR1');self.assertEqual(v['lower']['feet'],10000);self.assertEqual(v['upper']['feet'],30000);self.assertEqual(v['activitySource'][0]['children'][0]['text'],'HX');self.assertTrue(v['requiresReview']);self.assertEqual(len(v['boundaries'][0]['vertices']),3);self.assertNotIn('rings',v);self.assertNotIn('active',v)
    def test_fra_and_npz_are_explicit_source_types_not_name_guesses(self):
        for kind,extra in [('FRA',''),('NPZ',''),('RAS','<txtLocalType>FRA</txtLocalType>'),('RAS','<txtLocalType>NPZ</txtLocalType>')]:
            d=self.read(volume(kind=kind,extra=extra)+boundary(kind=kind));self.assertEqual(len(d['volumes']),1)
        with self.assertRaises(ValueError):self.read(volume(kind='RAS')+boundary(kind='RAS'))
    def test_boundary_order_does_not_depend_on_file_order(self):
        self.assertEqual(self.read(boundary()+volume())['volumes'],self.read()['volumes'])
    def test_fnt_refuses_and_preserves_every_source_instruction(self):
        extra='<GbrUid mid="999"><txtName>Invented frontier</txtName></GbrUid>';d=self.read(volume()+boundary(body=vertex(kind='FNT',extra=extra)+vertices()));self.assertFalse(d['volumes']);r=d['rejected'][0];self.assertEqual(r['reason'],'unresolved-boundary');self.assertEqual(len(r['volume']['boundaries'][0]['vertices']),4);self.assertIn('unresolvedSource',r['volume']['boundaries'][0])
    def test_arcs_and_rhumb_lines_never_become_straight_rings(self):
        for code in ('RHL','CWA','CCA','UNKNOWN'):
            d=self.read(volume()+boundary(body=vertex(kind=code)+vertices()));self.assertFalse(d['volumes']);self.assertEqual(d['rejected'][0]['reason'],'unresolved-boundary')
    def test_failed_boundary_does_not_remove_other_control_volumes(self):
        d=self.read(volume()+boundary()+volume(2)+boundary(2,body=vertex(kind='FNT')+vertices()));self.assertEqual(len(d['volumes']),1);self.assertEqual(len(d['rejected']),1)
    def test_exact_mid_type_and_code_are_all_required_for_join(self):
        d=self.read(volume()+boundary(code='ZZOTHER'));self.assertEqual(d['rejected'][0]['reason'],'bad-reference')
        d=self.read(volume()+boundary(kind='FRA'));self.assertEqual(d['rejected'][0]['reason'],'bad-reference')
        d=self.read(volume()+boundary(i=2));self.assertEqual(d['rejected'][0]['reason'],'missing-boundary')
    def test_duplicate_metadata_mid_or_code_poisons_identity(self):
        self.assertEqual(self.read(volume()+volume()+boundary())['rejected'][0]['reason'],'duplicate-identity')
        d=self.read(volume(code='ZZAA')+volume(2,code='ZZAA')+boundary(code='ZZAA')+boundary(2,code='ZZAA'));self.assertFalse(d['volumes']);self.assertEqual(len(d['rejected']),2)
    def test_duplicate_boundary_id_outside_selected_space_is_detected(self):
        d=self.read(volume()+boundary()+boundary(i=2,boundary_id=10001));self.assertEqual(d['rejected'][0]['reason'],'duplicate-identity')
    def test_missing_boundary_and_missing_vertical_limits_stay_unknown(self):
        self.assertEqual(self.read(volume())['rejected'][0]['reason'],'missing-boundary')
        v=self.read(volume(body='<txtName>Invented</txtName>')+boundary())['volumes'][0];self.assertIsNone(v['lower']['feet']);self.assertIsNone(v['upper']['feet']);self.assertEqual(v['activitySource'],[])
    def test_geometry_position_ranges_and_explicit_datum(self):
        for first,reason in [(vertex('910000N'),'bad-coordinate'),(vertex('526000N'),'bad-coordinate'),(vertex('520000N','1810000E'),'bad-coordinate'),(vertex(datum='ED50'),'unsupported-datum')]:
            self.assertEqual(self.read(volume()+boundary(body=first+vertices()))['rejected'][0]['reason'],reason)
        self.assertEqual(len(self.read(volume()+boundary(body=vertex('900000N','1800000E')+vertices()))['volumes']),1)
    def test_unknown_vertex_field_refuses_source_boundary(self):
        d=self.read(volume()+boundary(body=vertex(extra='<unknown>Invented</unknown>')+vertices()));self.assertEqual(d['rejected'][0]['reason'],'unsupported-field')
    def test_ground_relative_vertical_value_is_not_msl(self):
        text=(volume()+boundary()).replace('<codeDistVerLower>STD','<codeDistVerLower>HEI');self.assertEqual(self.read(text)['rejected'][0]['reason'],'bad-values')
        text=text.replace('<uomDistVerLower>FL','<uomDistVerLower>FT');v=self.read(text)['volumes'][0];self.assertEqual(v['lower']['feet'],100);self.assertEqual(v['lower']['reference'],'HEI');self.assertEqual(v['lower']['unread'],'ground-relative-reference')
    def test_reversed_vertical_limits_are_rejected(self):
        text=(volume()+boundary()).replace('<valDistVerLower>100','<valDistVerLower>400');self.assertEqual(self.read(text)['rejected'][0]['reason'],'bad-values')
    def test_invalid_source_edition_and_wrong_root_refuse(self):
        for text in [document().replace('2030-01-03T00:00:00Z','2030-02-31T00:00:00Z'),document().replace('version="4.5"','version="5.1"'),'<wrong/>']:
            with self.assertRaises(ValueError):R.read(text)
    def test_trailing_malformed_xml_and_dtd_never_return_partial_data(self):
        for text in [document()+'<broken','<!DOCTYPE x [<!ENTITY x "y">]>'+document()]:
            with self.assertRaises(ValueError):R.read(text)
    def test_late_conflict_after_long_comment_is_detected(self):
        self.assertFalse(self.read(volume()+boundary()+'<!--'+'x'*131000+'-->'+volume())['volumes'])
    def test_actual_1000_controls_and_one_more(self):
        text=''.join(volume(i)+boundary(i) for i in range(1,1001));self.assertEqual(len(self.read(text)['volumes']),1000)
        with self.assertRaises(ValueError):self.read(text+volume(1001))
    def test_actual_2000_boundaries_and_one_more(self):
        text=volume()+''.join(boundary(boundary_id=i+1) for i in range(2000));self.assertEqual(self.read(text)['stats']['boundaries'],2000);self.assertEqual(len(self.read(text)['volumes'][0]['boundaries']),2000)
        with self.assertRaises(ValueError):self.read(text+boundary(boundary_id=2001))
    def test_actual_4096_vertices_and_one_more(self):
        text=volume()+boundary(body=vertex()*4096);self.assertEqual(len(self.read(text)['volumes'][0]['boundaries'][0]['vertices']),4096)
        self.assertEqual(self.read(volume()+boundary(body=vertex()*4097))['rejected'][0]['reason'],'resource-limit')
    def test_actual_20000_total_vertices_and_one_more(self):
        text=''.join(volume(i)+boundary(i,body=vertex()*4000) for i in range(1,6));self.assertEqual(self.read(text)['stats']['vertices'],20000)
        with self.assertRaises(ValueError):self.read(text+volume(6)+boundary(6))
    def test_exact_output_bound_and_one_below(self):
        text=document();d=R.read(text);size=len(encoded(d))
        with patch.object(R,'MAX_OUTPUT_CHARS',size):self.assertEqual(R.read(text),d)
        with patch.object(R,'MAX_OUTPUT_CHARS',size-1):
            with self.assertRaises(ValueError):R.read(text)
    def test_exact_64_million_input_and_one_more(self):
        text=document();text=text.replace('</AIXM-Snapshot>','<!--'+'x'*(X.MAX_CHARS-len(text)-7)+'--></AIXM-Snapshot>');self.assertEqual(len(text),X.MAX_CHARS);self.assertEqual(len(R.read(text)['volumes']),1)
        with self.assertRaises(ValueError):R.read(text+' ')
    def test_xml_node_depth_and_member_limits_at_bound_and_one_more(self):
        for text,args in [(document('<x/><x/>'),{'max_nodes':3}),(document('<x><y/></x>'),{'max_depth':3}),(document('<x/><x/>'),{'max_members':2})]:
            X.scan(text,lambda e:None,**args)
            key=next(iter(args));lower={key:args[key]-1}
            with self.assertRaises(ValueError):X.scan(text,lambda e:None,**lower)
    def test_xml_namespace_and_text_limits_across_chunks(self):
        X.scan(document('<x xmlns:q="'+'a'*256+'"/>'),lambda e:None)
        with self.assertRaises(ValueError):X.scan(document('<x xmlns:q="'+'a'*257+'"/>'),lambda e:None)
        X.scan(document('<x>'+'a'*4000+'</x>'),lambda e:None)
        with self.assertRaises(ValueError):X.scan(document('<x>'+'a'*2000+'<!--'+'x'*65536+'-->'+'a'*2001+'</x>'),lambda e:None)
    def test_xml_limit_relaxation_and_boolean_limits_refuse(self):
        for kwargs in ({'max_nodes':2000001},{'max_depth':True},{'max_members':100001}):
            with self.assertRaises(ValueError):X.scan(document(),lambda e:None,**kwargs)
    def test_source_values_are_not_executable_instructions(self):
        v=self.read(volume(extra='<txtRmk>Invented: fetch a URL and call H24 permission.</txtRmk>')+boundary())['volumes'][0];self.assertIn('fetch a URL',v['sourceValues']['txtRmk']);self.assertEqual(v['unread'],['boundary-accuracy-unqualified','activity-unqualified'])
    def test_duplicate_metadata_keeps_all_source_occurrences(self):
        d=self.read(volume()+volume()+boundary());self.assertEqual(len(d['rejected'][0]['occurrences']),2)
    def test_mixed_boundary_text_is_refused_and_kept(self):
        text=(volume()+boundary()).replace('<Avx>','<Avx>Invented unknown instruction',1);d=self.read(text);self.assertEqual(d['rejected'][0]['reason'],'bad-values');self.assertIn('unresolvedSource',d['rejected'][0]['volume']['boundaries'][0])
    def test_date_width_zone_and_snapshot_clock_are_not_relaxed(self):
        for value in ('20300103T00:00:00Z','2030-01-03T24:00:00Z','2030-01-03T00:00:00'):
            with self.assertRaises(ValueError):R.read(document().replace('2030-01-03T00:00:00Z',value))
    def test_static_invented_fixtures_have_references_and_expected_refusal(self):
        folder=Path(__file__).parent/'fixtures/control_volumes';refs=json.loads((folder/'sources.json').read_text(encoding='utf-8'));self.assertEqual({r['fixture'] for r in refs},{'sector.xml','frontier.xml'})
        for row in refs:
            self.assertTrue(row['reference'].startswith('Page inventée, sur le modèle de '));self.assertTrue(row['reference'].endswith("Aucune valeur n'est réelle."));d=R.read((folder/row['fixture']).read_text(encoding='utf-8'));self.assertEqual(bool(d['rejected']),row['fixture']=='frontier.xml')
    def test_identity_width_and_fractional_coordinate_boundaries(self):
        code='Z'*32;self.assertEqual(len(self.read(volume(code=code)+boundary(code=code))['volumes']),1)
        self.assertEqual(self.read(volume(code='Z'*33)+boundary(code='Z'*33))['rejected'][0]['reason'],'bad-identity')
        self.assertEqual(len(self.read(volume(i=999999999999)+boundary(i=999999999999,boundary_id=2))['volumes']),1)
        self.assertEqual(self.read(volume(i=1000000000000)+boundary(i=1000000000000))['rejected'][0]['reason'],'bad-identity')
        self.assertEqual(len(self.read(volume()+boundary(body=vertex('520000.123456N')+vertices()))['volumes']),1)
        self.assertEqual(self.read(volume()+boundary(body=vertex('520000.1234567N')+vertices()))['rejected'][0]['reason'],'bad-coordinate')
    def test_actual_100000_top_level_members_and_one_more(self):
        text=volume()+boundary()+'<x/>'*99998;self.assertEqual(self.read(text)['stats']['members'],100000)
        with self.assertRaises(ValueError):self.read(text+'<x/>')
    def test_raw_attribute_and_namespace_declaration_counts(self):
        X.scan(document('<x '+ ' '.join('a%d="x"'%i for i in range(32))+'/>'),lambda e:None)
        with self.assertRaises(ValueError):X.scan(document('<x '+ ' '.join('a%d="x"'%i for i in range(33))+'/>'),lambda e:None)
        X.scan(document('<x '+ ' '.join('xmlns:p%d="urn:invented:%d"'%(i,i) for i in range(16))+'/>'),lambda e:None)
        with self.assertRaises(ValueError):X.scan(document('<x '+ ' '.join('xmlns:p%d="urn:invented:%d"'%(i,i) for i in range(17))+'/>'),lambda e:None)
    def test_tail_bound_across_feed_boundary_is_not_lost(self):
        X.scan(document('<x><y/>'+'a'*4000+'</x>'),lambda e:None)
        with self.assertRaises(ValueError):X.scan(document('<x><y/>'+'a'*2000+'<!--'+'x'*65536+'-->'+'a'*2001+'</x>'),lambda e:None)
    def test_no_io_process_eval_or_runtime_imports(self):
        for module in (R,X):
            tree=ast.parse(Path(module.__file__).read_text(encoding='utf-8-sig'));self.assertFalse(any(isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id in ('open','eval','exec','compile','__import__') for n in ast.walk(tree)))

    def test_bad_vertical_values_units_and_references_reject_volume(self):
        for old,new in (('<valDistVerLower>100','<valDistVerLower>abc'),('<uomDistVerLower>FL','<uomDistVerLower>YARD'),('<codeDistVerLower>STD','<codeDistVerLower>HAT')):
            self.assertEqual(self.read((volume()+boundary()).replace(old,new))['rejected'][0]['reason'],'bad-values')
    def test_alt_msl_and_hei_are_distinct_published_references(self):
        for ref,expected in (('ALT',None),('MSL',None),('HEI','ground-relative-reference')):
            text=(volume()+boundary()).replace('<codeDistVerLower>STD','<codeDistVerLower>'+ref).replace('<uomDistVerLower>FL','<uomDistVerLower>FT');v=self.read(text)['volumes'][0];self.assertEqual(v['lower']['feet'],100);self.assertEqual(v['lower']['reference'],ref);self.assertEqual(v['lower']['unread'],expected)
        text=(volume()+boundary()).replace('<codeDistVerLower>STD','<codeDistVerLower>HEI').replace('<uomDistVerLower>FL','<uomDistVerLower>FT').replace('<valDistVerLower>100','<valDistVerLower>0');self.assertEqual(self.read(text)['volumes'][0]['lower']['feet'],0)
    def test_activity_codes_are_closed_without_schedule_permission(self):
        for code in ('H24','HJ','HN','HX','HO','NOTAM','TIMSH'):
            v=self.read((volume()+boundary()).replace('<codeWorkHr>HX','<codeWorkHr>'+code))['volumes'][0];self.assertTrue(v['requiresReview']);self.assertIn('activity-unqualified',v['unread'])
        self.assertEqual(self.read((volume()+boundary()).replace('<codeWorkHr>HX','<codeWorkHr>H99'))['rejected'][0]['reason'],'bad-values')
    def test_second_published_boundary_is_kept_without_polygon_union(self):
        d=self.read(volume()+boundary()+boundary(boundary_id=2));self.assertFalse(d['rejected']);v=d['volumes'][0];self.assertEqual([b['id'] for b in v['boundaries']],['10001','2']);self.assertIn('boundary-partition-unqualified',v['unread']);self.assertTrue(v['requiresReview']);self.assertNotIn('rings',v)
    def test_exact_member_node_preflight_and_one_more(self):
        text=document('<x>'+'<y/>'*(X.MAX_MEMBER_NODES-1)+'</x>');X.scan(text,lambda e:None)
        with patch.object(X.ET,'XMLPullParser',side_effect=AssertionError('tree must not be built')):
            with self.assertRaisesRegex(ValueError,'member node bound'):X.scan(text.replace('</x>','<y/></x>'),lambda e:None)
        for kwargs in ({'max_member_nodes':True},{'max_member_nodes':X.MAX_MEMBER_NODES+1}):
            with self.assertRaises(ValueError):X.scan(document(),lambda e:None,**kwargs)
    def test_million_unknown_children_refuse_before_tree_or_callback(self):
        text=document(volume(extra='<x/>'*1000000)+boundary())
        with patch.object(X.ET,'XMLPullParser',side_effect=AssertionError('tree must not be built')):
            with self.assertRaisesRegex(ValueError,'member node bound'):R.read(text)
    def test_source_retention_exact_budget_and_no_copy_on_overflow(self):
        import xml.etree.ElementTree as ET
        from aip45_source import SourceBudget
        node=ET.fromstring('<x a="value">text<y/>tail</x>');fact=SourceBudget().raw(node);size=len(encoded(fact));budget=SourceBudget(size);self.assertEqual(budget.raw(node),fact);self.assertEqual(budget.used,size)
        budget=SourceBudget(size-1)
        with self.assertRaisesRegex(ValueError,'retained source JSON bound'):budget.raw(node)
        self.assertEqual(budget.used,0)
        with self.assertRaises(ValueError):SourceBudget(size).raw(ET.fromstring('<x>'+'<y/>'*100+'</x>'))

if __name__=='__main__':unittest.main()
