"""Exact and refused source paths on wholly invented AIXM 4.5 messages."""
import ast,json,sys,unittest
from decimal import localcontext
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import aip45_frontier_paths as R
from aip_fact_encoding import encoded
from frontier_path_fixtures import document,border,boundary,avx,vertex,pos,sample

class FrontierPaths(unittest.TestCase):
    def read(self,body=None):return R.read(sample() if body is None else document(body))
    def test_exact_envelope_positions_and_forward_indices(self):
        d=self.read();self.assertEqual(set(d),{'schema','source','borders','borderRejected','resolved','rejected','stats'});self.assertEqual(d['schema'],1);self.assertFalse(d['rejected']);self.assertFalse(d['borderRejected']);self.assertTrue(all(type(v)is int for v in d['stats'].values()));b=d['borders'][0];self.assertEqual(b['vertices'][0],{'instruction':'GRC','latitudeDms':'520000N','longitudeDms':'0110000E','datum':'WGE'});self.assertEqual(b['vertices'][-1]['instruction'],'END');self.assertNotIn('rings',b);v=d['resolved'][0];self.assertEqual(set(v),{'id','volume','source','frontiers','requiresReview','unread'});self.assertEqual(v['frontiers'][0]['path'],{'fromIndex':0,'toIndex':2,'orientation':'forward','indices':[0,1,2]});self.assertTrue(v['requiresReview']);self.assertEqual(v['unread'],R.REVIEW+['volume-reference-unresolved'])
    def test_reverse_source_path_preserves_interior_vertices(self):
        v=self.read(border()+boundary(start=3,end=0))['resolved'][0]['frontiers'][0];self.assertEqual(v['path']['indices'],[3,2,1,0]);self.assertEqual(v['path']['orientation'],'reverse')
    def test_terminal_fnt_uses_published_closed_abd_next_vertex(self):
        v=self.read(border()+boundary(body=avx(0)+avx(1)+avx(3,'FNT')))['resolved'][0]['frontiers'][0];self.assertEqual((v['vertexIndex'],v['nextVertexIndex']),(2,0));self.assertEqual(v['path']['indices'],[3,2,1,0])
    def test_numeric_trailing_zeroes_match_but_precision_is_preserved(self):
        text=(border()+boundary()).replace('<geoLat>520000N','<geoLat>520000.0000N');v=self.read(text)['resolved'][0]['frontiers'][0];self.assertEqual(v['start']['latitudeDms'],'520000.0000N');self.assertEqual(v['path']['indices'],[0,1,2])
    def test_nearby_anchor_is_not_snapped_or_given_a_path(self):
        d=self.read(border()+boundary().replace('520000N','520000.000001N'));self.assertFalse(d['resolved']);f=d['rejected'][0]['boundary']['frontiers'][0];self.assertEqual(f['reason'],'unmatched-anchor');self.assertIsNone(f['path']);self.assertGreater(f['diagnostics']['start']['nearestVertexGapNm'],0);self.assertEqual(f['diagnostics']['start']['exactMatches'],0)
    def test_any_unresolved_fnt_suppresses_all_paths_of_that_boundary(self):
        body=avx(0,'FNT')+avx(2)+avx(1,'FNT',border_mid=99)+avx(3);d=self.read(border()+boundary(body=body));self.assertFalse(d['resolved']);f=d['rejected'][0]['boundary']['frontiers'];self.assertEqual(f[0]['reason'],'boundary-incomplete');self.assertTrue(all(v['path'] is None for v in f));self.assertEqual(f[1]['reason'],'missing-border')
    def test_reference_name_must_agree_without_alias(self):
        d=self.read(border()+boundary(body=avx(0,'FNT',name='OTHER')+avx(2)+avx(1)));self.assertEqual(d['rejected'][0]['reason'],'bad-border-reference')
    def test_duplicate_border_identity_poisoned_even_after_late_comment(self):
        d=self.read(border()+boundary()+'<!--'+'x'*70000+'-->'+border());self.assertFalse(d['resolved']);self.assertEqual(len(d['borderRejected']),2);self.assertEqual(d['rejected'][0]['reason'],'duplicate-border')
    def test_duplicate_abd_outside_fnt_scope_still_poisoned(self):
        d=self.read(border()+boundary()+boundary(body=avx(0)+avx(1)+avx(2)));self.assertEqual(d['rejected'][0]['reason'],'duplicate-boundary')
    def test_source_file_order_does_not_change_exact_resolution(self):
        a=self.read(border()+boundary());b=self.read(boundary()+border());self.assertEqual(a['resolved'],b['resolved']);self.assertEqual(a['borders'],b['borders'])
    def test_end_missing_misplaced_or_repeated_coordinates_refuse_border(self):
        for text in (border().replace('END','GRC'),border().replace('<codeType>GRC','<codeType>END',1),border().replace(pos(3),pos(0))):
            d=self.read(text+boundary());self.assertFalse(d['resolved']);self.assertEqual(len(d['borderRejected']),1);self.assertEqual(d['rejected'][0]['reason'],'invalid-border')
    def test_unsupported_geometry_or_datum_never_becomes_a_chord(self):
        for old,new in (('GRC','CWA'),('WGE','ED50'),('520000N','526000N')):
            d=self.read(border().replace(old,new)+boundary());self.assertFalse(d['resolved']);self.assertEqual(d['rejected'][0]['reason'],'invalid-border')
        d=self.read(border()+boundary(body=avx(0,'FNT')+avx(2,'CWA')+avx(1)));self.assertEqual(d['rejected'][0]['reason'],'unsupported-instruction')
    def test_unknown_vertex_fields_and_equipment_links_refuse_boundary(self):
        for extra in ('<unknown>invented</unknown>','<DpnUidSpn mid="2"><codeId>ZAAAB</codeId></DpnUidSpn>'):
            d=self.read(border()+boundary().replace('</Avx>',extra+'</Avx>',1));self.assertEqual(d['rejected'][0]['reason'],'unsupported-field');self.assertEqual(d['rejected'][0]['boundary']['frontiers'],[])
    def test_same_exact_anchor_cannot_choose_a_closed_traversal(self):
        d=self.read(border()+boundary(start=0,end=0));self.assertEqual(d['rejected'][0]['reason'],'ambiguous-traversal')
    def test_bad_owner_does_not_remove_other_complete_boundaries(self):
        d=self.read(border()+boundary()+boundary(11).replace('<codeId>ZZSECTOR1','<codeId>bad-code'));self.assertEqual(len(d['resolved']),1);self.assertEqual(len(d['rejected']),1)
    def test_no_fnt_is_not_a_nil_declaration(self):
        with self.assertRaises(ValueError):self.read(border())
    def test_full_xml_close_and_edition_errors_refuse(self):
        for text in (sample()+'<broken',sample().replace('2030-01-03','2030-02-31'),'<!DOCTYPE x>'+sample(),sample().replace('T00:00:00Z','T24:00:00Z')):
            with self.assertRaises(ValueError):R.read(text)
    def test_caller_decimal_context_does_not_change_resolution(self):
        expected=self.read()
        with localcontext() as c:c.prec=4;self.assertEqual(self.read(),expected)
    def test_actual_256_borders_and_one_more(self):
        text=''.join(border(i) for i in range(1,257))+boundary();self.assertEqual(len(self.read(text)['borders']),256)
        with self.assertRaises(ValueError):self.read(text+border(257))
    def test_actual_4096_border_vertices_and_one_more(self):
        self.assertEqual(len(self.read(border(count=4096)+boundary())['borders'][0]['vertices']),4096)
        d=self.read(border(count=4097)+boundary());self.assertEqual(d['borderRejected'][0]['reason'],'resource-limit')
        body=avx(0,'FNT')+avx(2)+avx(1)*4094;self.assertEqual(len(self.read(border()+boundary(body=body))['resolved']),1)
        self.assertEqual(self.read(border()+boundary(body=body+avx(1)))['rejected'][0]['reason'],'resource-limit')
    def test_actual_20000_examined_border_vertices_and_one_more(self):
        text=''.join(border(i,count=4000) for i in range(1,6))+boundary();self.assertEqual(self.read(text)['stats']['border_vertices'],20000)
        with self.assertRaises(ValueError):self.read(text+border(6,count=1))
    def test_actual_2000_boundary_occurrences_and_one_more(self):
        text=border()+''.join(boundary(i+10) for i in range(2000));self.assertEqual(len(self.read(text)['resolved']),2000)
        with self.assertRaises(ValueError):self.read(text+boundary(3000))
    def test_path_index_cost_exact_and_one_beyond(self):
        with patch.object(R,'MAX_PATH_INDICES',3):self.assertEqual(self.read()['stats']['path_indices'],3)
        with patch.object(R,'MAX_PATH_INDICES',2):
            with self.assertRaises(ValueError):self.read()
    def test_diagnostic_cost_exact_and_one_beyond(self):
        text=border()+boundary().replace('520000N','520000.000001N')
        with patch.object(R,'MAX_DISTANCE_CHECKS',4):self.assertEqual(self.read(text)['stats']['distance_checks'],4)
        with patch.object(R,'MAX_DISTANCE_CHECKS',3):
            with self.assertRaises(ValueError):self.read(text)
    def test_exact_output_cost_including_repeated_references(self):
        expected=self.read();size=len(encoded(expected));self.assertEqual(R.bounded_output(expected),size)
        with patch.object(R,'MAX_OUTPUT_CHARS',size):self.assertEqual(self.read(),expected)
        with patch.object(R,'MAX_OUTPUT_CHARS',size-1):
            with self.assertRaises(ValueError):self.read()
        shared={'x':'a'*4000};value=[shared]*10000
        with patch.object(R,'MAX_OUTPUT_CHARS',10000):
            with self.assertRaises(ValueError):R.bounded_output(value)
    def test_source_retention_and_pre_tree_guards_are_not_bypassed(self):
        from aip45_source import SourceBudget
        import aip_control_xml as X
        with patch.object(R,'SourceBudget',lambda:SourceBudget(1)):
            with self.assertRaises(ValueError):self.read()
        with patch.object(X.ET,'XMLPullParser',side_effect=AssertionError('tree must not be built')):
            with self.assertRaises(ValueError):self.read(border()+'<Other>'+'<x/>'*1000000+'</Other>'+boundary())
    def test_no_io_process_network_or_dynamic_execution(self):
        tree=ast.parse(Path(R.__file__).read_text(encoding='utf-8-sig'));self.assertFalse(any(isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id in ('open','eval','exec','compile','__import__') for n in ast.walk(tree)))

    def test_published_two_vertex_boundary_does_not_invent_a_third_anchor(self):
        d=self.read(border()+boundary(body=avx(0,'FNT')+avx(3)));self.assertEqual(d['resolved'][0]['frontiers'][0]['path']['indices'],[0,1,2,3])
    def test_internal_repeated_vertices_are_preserved_but_ambiguous_anchor_refuses(self):
        b=border(count=5).replace(pos(2),pos(1));d=self.read(b+boundary(start=0,end=4));self.assertEqual(d['resolved'][0]['frontiers'][0]['path']['indices'],[0,1,2,3,4]);self.assertIn('repeated-source-vertices',d['borders'][0]['unread'])
        d=self.read(b+boundary(start=1,end=4));self.assertFalse(d['resolved']);f=d['rejected'][0]['boundary']['frontiers'][0];self.assertEqual(f['reason'],'ambiguous-anchor');self.assertEqual(f['diagnostics']['start']['exactMatches'],2)
    def test_volume_identifier_uses_the_control_volume_form_and_keeps_remarks(self):
        for code in ('ZZSECTOR1','ZZ','Z'*32):
            text=(border()+boundary()).replace('ZZSECTOR1',code).replace('</AbdUid>','</AbdUid><txtRmk>Invented restricted use note.</txtRmk>');v=self.read(text)['resolved'][0];self.assertEqual(v['volume']['code'],code);self.assertIn('remarks-uninterpreted',v['unread']);self.assertIn('Invented restricted use note.',encoded(v['source']))
        for code in ('ZZA.1','ZZAA-F','ZZA_B','Z','Z'*33,'AA AA','&quot;','&lt;','&amp;'):
            self.assertEqual(self.read((border()+boundary()).replace('ZZSECTOR1',code))['rejected'][0]['reason'],'bad-volume-reference')
    def test_uid_names_are_not_repaired_by_whitespace_normalization(self):
        d=self.read(border()+boundary().replace('INVENTED_BORDER_1',' INVENTED_BORDER_1 '));self.assertFalse(d['resolved']);self.assertEqual(d['rejected'][0]['reason'],'bad-identity')

    def test_actual_4096_frontier_references_and_one_more(self):
        body=''.join(avx(0 if i%2==0 else 2,'FNT') for i in range(1024));text=border()+''.join(boundary(i+10,body=body) for i in range(4));self.assertEqual(self.read(text)['stats']['frontier_references'],4096)
        with self.assertRaises(ValueError):self.read(text+boundary(50))
    def test_actual_20000_boundary_vertices_and_one_more(self):
        body=avx(0,'FNT')+avx(2)+avx(1)*3998;text=border()+''.join(boundary(i+10,body=body) for i in range(5));self.assertEqual(self.read(text)['stats']['boundary_vertices'],20000)
        bad=border()+''.join(boundary(i+10,body=body) for i in range(4))+boundary(14,body=body+avx(1))
        with self.assertRaises(ValueError):self.read(bad)
    def test_actual_100000_path_indices_and_one_more(self):
        base=border(count=4096)+''.join(boundary(i+10,end=3999) for i in range(24));self.assertEqual(self.read(base+boundary(100,end=3999))['stats']['path_indices'],100000)
        with self.assertRaises(ValueError):self.read(base+boundary(100,end=4000))
    def test_actual_two_million_diagnostic_checks_and_one_more(self):
        text=border(count=4000)+''.join(boundary(i+10).replace('520000N','520000.000001N') for i in range(500));self.assertEqual(self.read(text)['stats']['distance_checks'],2000000)
        with patch.object(R,'MAX_DISTANCE_CHECKS',1999999):
            with self.assertRaises(ValueError):self.read(text)
    def test_actual_sixteen_million_output_characters_without_large_encoding(self):
        value=['a'*4000]*3997+['a'*5];self.assertEqual(R.bounded_output(value),16000000)
        with self.assertRaises(ValueError):R.bounded_output(value[:-1]+['a'*6])
    def test_actual_64_million_input_characters_and_one_more(self):
        import aip_control_xml as X
        text=sample();text=text.replace('</AIXM-Snapshot>','<!--'+'x'*(X.MAX_CHARS-len(text)-7)+'--></AIXM-Snapshot>');self.assertEqual(len(text),64000000);self.assertEqual(len(R.read(text)['resolved']),1)
        with self.assertRaises(ValueError):R.read(text+' ')
    def test_static_invented_fixtures_have_references_and_refused_gap(self):
        folder=Path(__file__).parent/'fixtures/frontier_paths';refs=json.loads((folder/'sources.json').read_text(encoding='utf-8'));self.assertEqual({r['fixture'] for r in refs},{'exact.xml','gap.xml'})
        for row in refs:
            self.assertTrue(row['reference'].startswith('Page inventée, sur le modèle de '));self.assertTrue(row['reference'].endswith("Aucune valeur n'est réelle."));d=R.read((folder/row['fixture']).read_text(encoding='utf-8'));self.assertEqual(bool(d['rejected']),row['fixture']=='gap.xml')

    def test_identity_width_limits_and_unknown_source_nodes(self):
        name='Z'*128;text=(border(name=name)+boundary(body=avx(0,'FNT',name=name)+avx(2)+avx(1))).replace('mid="1"','mid="999999999999"');self.assertEqual(len(self.read(text)['resolved']),1)
        self.assertFalse(self.read(text.replace(name,name+'Z'))['resolved']);self.assertFalse(self.read(text.replace('999999999999','1000000000000'))['resolved'])
        d=self.read(border().replace('</Gbr>','<unknown>Invented</unknown></Gbr>')+boundary());self.assertEqual(d['borderRejected'][0]['reason'],'unsupported-field')
    def test_dms_limits_and_precision_are_not_repaired(self):
        for valid in ('520000.123456N','900000N'):
            self.assertEqual(len(self.read((border()+boundary()).replace('520000N',valid))['resolved']),1)
        self.assertEqual(len(self.read((border()+boundary()).replace('0110000E','1800000E'))['resolved']),1)
        for bad in ('520000.1234567N','526000N','520060N','910000N','N520000'):
            self.assertFalse(self.read(border().replace('520000N',bad)+boundary())['resolved'])

if __name__=='__main__':unittest.main()
