"""Invented AIXM route facts, not permission or installed-source tests."""
import ast, json, pathlib, sys, time, unittest
from unittest.mock import patch
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'tools'))
import aip_aixm_route_facts as R
from aip_fact_budget import encoded
from aixm_route_fixtures import document, value, link, member, segment, column, table, sample, layer, sheet, note, availability, FIX, COLUMN

class RouteFactsTests(unittest.TestCase):
    def read(self,s=None):return R.read(sample() if s is None else s)
    def fact(self,s):return self.read(document(s))['segments'][0]
    def refused(self,s,reason):
        out=self.read(document(s));self.assertFalse(out['segments']);self.assertEqual(out['rejected'][0]['reason'],reason)
    def test_exact_envelope_and_finite_json(self):
        d=self.read();self.assertEqual(set(d),{'snapshot','segments','columns','tables','rejected','stats'});self.assertEqual(json.loads(encoded(d)),d);self.assertFalse(d['rejected']);self.assertTrue(all(type(v) is int for v in d['stats'].values()))
        self.assertEqual(set(d['segments'][0]),{'uuid','lifetime','requiresReview','routeUuid','start','end','publishedLengthNm','publishedTracksDeg','lower','upper','sourceValues','availability','notes','unread'})
    def test_independent_invented_endpoint_positions_verify_printed_distance(self):
        import aip_aixm_points as P, proc_geometry as G
        from aixm_snapshot_fixtures import feature
        positioned=document(feature(0,position='55 10')+feature(1,position='55.016666667 10'))
        points={p['uuid']:p for p in P.read(positioned)['points']};p=self.read()['segments'][0];a=points[p['start']['uuid']];z=points[p['end']['uuid']]
        crs,nm=G.bearing_nm((a['lat'],a['lon']),(z['lat'],z['lon']));self.assertLess(abs(nm-p['publishedLengthNm']),.01);self.assertAlmostEqual(crs,p['publishedTracksDeg']['trueTrack'],places=4)
        changed=self.fact(segment(length='9'));self.assertGreater(abs(nm-changed['publishedLengthNm']),7);self.assertNotIn('lat',changed['start']);self.assertEqual(changed['publishedLengthNm'],9)
    def test_static_invented_fixture_and_reference(self):
        folder=pathlib.Path(__file__).parent/'fixtures/aixm_route_facts';self.assertEqual(self.read((folder/'availability.xml').read_text(encoding='utf-8')),self.read())
        entries=json.loads((folder/'sources.json').read_text(encoding='utf-8'));self.assertEqual(entries[0]['fixture'],'availability.xml');self.assertTrue(entries[0]['reference'].startswith('Page inventée, sur le modèle de '));self.assertTrue(entries[0]['reference'].endswith("Aucune valeur n'est réelle."))
    def test_component_has_no_file_network_process_or_dynamic_import(self):
        tree=ast.parse(pathlib.Path(R.__file__).read_text(encoding='utf-8'));self.assertFalse(any(isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id in ('open','eval','exec','__import__','getattr') for n in ast.walk(tree)))
        self.assertFalse(any(isinstance(n,(ast.Import,ast.ImportFrom)) and any(a.name.split('.')[0] in ('os','subprocess','socket','pathlib','urllib','requests') for a in n.names) for n in ast.walk(tree)))
    def test_forward_and_backward_floors_are_not_unioned(self):
        s=self.read()['segments'][0];a,b=s['availability'];self.assertEqual((a['direction'],a['layers'][0]['lower']['feet']),('FORWARD',6400));self.assertEqual((b['direction'],b['layers'][0]['lower']['feet']),('BACKWARD',5800));self.assertEqual(s['lower']['feet'],5800)
        self.assertEqual([x['status'] for x in s['availability']],['OPEN','OTHER:CDR1']);self.assertTrue(all(x['requiresReview'] for x in s['availability']));self.assertNotIn('dir',s)
    def test_closed_and_conditional_status_do_not_become_open_permission(self):
        for status in ('CLOSED','COND','OTHER:CDR1',None):
            a=self.fact(segment(av=availability(status=status)))['availability'][0];self.assertEqual(a['status'],status);self.assertTrue(a['requiresReview'])
    def test_raw_timesheet_does_not_become_h24(self):
        a=self.read()['segments'][0]['availability'][0];t=a['timesheets'][0];self.assertEqual(t['timeReference']['value'],'UTC');self.assertEqual(t['startTime']['value'],t['endTime']['value']);self.assertEqual(t['startDate']['value'],'02-04');self.assertIsNone(t['startEvent']['value']);self.assertNotIn('active',a);self.assertNotIn('hours',a)
    def test_event_and_day_til_timesheet_cells_survive(self):
        a=self.fact(segment(av=availability(sheets=sheet(value('startEvent','SR')+value('startTimeRelativeEvent','-15')+value('dayTil','FRI')))))['availability'][0];t=a['timesheets'][0];self.assertEqual(t['startEvent']['value'],'SR');self.assertEqual(t['startTimeRelativeEvent']['value'],'-15');self.assertEqual(t['dayTil']['value'],'FRI')
    def test_notes_are_source_data_not_commands(self):
        n=self.read()['segments'][0]['availability'][1]['notes'][0];self.assertEqual(n['texts'],[{'lang':'eng','text':'Consult the invented availability bulletin.'}]);self.assertEqual(n['propertyName']['value'],'status');self.assertEqual(n['purpose']['value'],'REMARK')
    def test_unknown_zone_is_retained_and_never_utc_by_default(self):
        self.assertEqual(self.read()['snapshot'],{'value':'2030-01-03T00:00:00','timezone':None});self.assertEqual(self.read(document(segment(stamp='2030-01-03T00:00:00Z')))['snapshot']['timezone'],'Z')
        with self.assertRaisesRegex(ValueError,'mixed'):self.read(document(segment()+segment(1,stamp='2030-01-03T00:00:00Z')))
    def test_lifetime_is_retained_and_does_not_assert_activation(self):
        lifetime='<a:featureLifetime><g:TimePeriod><g:beginPosition>2029-01-01T00:00:00</g:beginPosition><g:endPosition indeterminatePosition="unknown"/></g:TimePeriod></a:featureLifetime>'
        p=self.fact(segment(extra=lifetime));self.assertEqual(p['lifetime']['endPosition'],{'value':None,'indeterminate':'unknown'});self.assertEqual(p['lifetime']['beginPosition']['value'],'2029-01-01T00:00:00');self.assertTrue(p['requiresReview'])
    def test_published_length_is_not_replaced_by_geometry(self):
        curve='<a:curveExtent><g:Curve><g:posList>55 10 55.016666667 10</g:posList></g:Curve></a:curveExtent>'
        for length,unit,expected in [('1','NM',1),('1852','M',1),('1.852','KM',1),('1',None,None),('unknown','NM',None),(None,'NM',None)]:
            d=self.read(document(segment(length=length,unit=unit,extra=curve)));p=d['segments'][0];self.assertEqual(p['publishedLengthNm'],expected);self.assertNotIn('lat',p['start']);self.assertEqual(d['stats']['geometry_parts_unread'],1)
    def test_forward_reverse_tracks_are_independent_typed_bearings(self):
        p=self.read()['segments'][0];self.assertEqual(p['publishedTracksDeg'],{'trueTrack':0.0,'magneticTrack':None,'reverseTrueTrack':179.8,'reverseMagneticTrack':None})
        self.assertEqual(self.fact(segment().replace('<a:trueTrack>0</a:trueTrack>',value('trueTrack','360')))['publishedTracksDeg']['trueTrack'],360)
        for v in ('361','-1','NaN'):
            p=self.fact(segment().replace('<a:trueTrack>0</a:trueTrack>',value('trueTrack',v)));self.assertIsNone(p['publishedTracksDeg']['trueTrack']);self.assertIn('trueTrack',p['unread'])
    def test_numeric_unit_and_vertical_basis_are_not_invented(self):
        for v,u,ref,expected in [('64','FL','STD',6400),('6400','FT','MSL',6400),('1950.72','M','MSL',6400),('64',None,'STD',None),('64','FL','MSL',None),('64','FT','UNKNOWN',None)]:
            a=self.fact(segment(av=availability(layers=layer(v,u,ref))))['availability'][0]['layers'][0]['lower'];self.assertEqual(a['feet'],expected);self.assertEqual(a['reference']['value'],ref)
        a=self.fact(segment(av=availability(layers=layer('6400','FT',None))))['availability'][0]['layers'][0]['lower'];self.assertEqual(a['feet'],6400);self.assertIsNone(a['reference']['value'])
    def test_nil_upper_is_not_unlimited(self):
        upper=self.read()['segments'][0]['upper'];self.assertIsNone(upper['feet']);self.assertFalse(upper['unlimited']);self.assertEqual(upper['source']['nilReason'],'unknown')
        p=self.fact(segment().replace(value('upperLimit',None,'FL'),value('upperLimit','UNL')));self.assertTrue(p['upper']['unlimited']);self.assertIsNone(p['upper']['feet'])
    def test_layers_keep_order_references_and_interpretation(self):
        p=self.fact(segment(av=availability(layers=layer('6400')+layer('150','FL','STD'))));layers=p['availability'][0]['layers'];self.assertEqual([x['lower']['feet'] for x in layers],[6400,15000]);self.assertEqual(layers[0]['levelSeriesUuid'],COLUMN);self.assertEqual(layers[0]['altitudeInterpretation']['value'],'BETWEEN')
    def test_literal_standard_levels_no_parity_or_above_410_synthesis(self):
        c=self.read()['columns'][0];self.assertEqual([v['feet'] for v in c['levels']],[33000,45000,49000]);self.assertEqual(c['series']['value'],'ODD');self.assertEqual(c['separation']['value'],'RVSM');self.assertFalse(self.read()['stats']['unresolved_series_refs']);self.assertIsNone(self.read()['tables'][0]['standardICAO']['value'])
    def test_column_unit_does_not_fill_a_missing_level_unit(self):
        c=self.read(document(column(levels=[('450',None)])))['columns'][0];self.assertIsNone(c['levels'][0]['feet']);self.assertIn('verticalDistance-unit',c['levels'][0]['unread'])
    def test_literal_order_duplicates_and_non_rvsm_are_preserved(self):
        c=self.read(document(column(levels=[('490','FL'),('330','FL'),('330','FL')]).replace('RVSM','NON_RVSM')))['columns'][0];self.assertEqual([v['feet'] for v in c['levels']],[49000,33000,33000]);self.assertEqual(c['separation']['value'],'NON_RVSM')
    def test_unresolved_uuid_is_counted_without_name_alias(self):
        d=self.read(document(segment()+column()));self.assertEqual(d['stats']['unresolved_series_refs'],0);self.assertEqual(d['stats']['unresolved_table_refs'],1);d=self.read(document(segment()));self.assertEqual(d['stats']['unresolved_series_refs'],1)
    def test_long_reference_title_is_evidence_never_coordinate_fallback(self):
        s=segment().replace('pointChoice_fixDesignatedPoint x:href','pointChoice_fixDesignatedPoint x:title="'+'Q'*4000+'" x:href',1);p=self.fact(s);self.assertEqual(len(p['start']['title']),4000);self.assertNotIn('lat',p['start'])
        with self.assertRaises(ValueError):self.read(document(s.replace('Q'*4000,'Q'*4001)))
    def test_endpoint_must_be_an_exact_typed_uuid_reference(self):
        self.refused(segment().replace('urn:uuid:'+FIX,'https://invalid.example/fix'),'bad-endpoint')
        s=segment().replace('pointChoice_fixDesignatedPoint','pointChoice_navaidSystem');self.assertEqual(self.fact(s)['start']['feature'],'Navaid')
        self.refused(segment().replace('pointChoice_fixDesignatedPoint','pointChoice_location'),'bad-endpoint')
    def test_unknown_direction_kept_raw_with_unread_code(self):
        p=self.fact(segment(av=availability('SIDEWAYS')))['availability'][0];self.assertIsNone(p['direction']);self.assertEqual(p['unread'],['direction']);self.assertEqual(p['sourceValues']['direction']['value'],'SIDEWAYS')
    def test_bad_field_nil_and_retyping_refuse_whole_identity(self):
        self.refused(segment(extra=value('unexpected','x')),'unsupported-field')
        for old in ('<a:RouteSegment>','<a:AirspaceLayer>','<a:RouteAvailability>','<a:availability>'):
            s=segment().replace(old,old[:-1]+' xmlns:i="http://www.w3.org/2001/XMLSchema-instance" i:nil="true">');self.refused(s,'bad-values')
        self.refused(segment().replace('<a:length ','<a:length nilReason="unknown" '),'bad-values')
    def test_duplicate_identity_poisoned_even_if_other_occurrence_refused(self):
        d=self.read(document(segment()+segment().replace('urn:uuid:'+FIX,'bad')));self.assertFalse(d['segments']);self.assertEqual([x['reason'] for x in d['rejected']],['duplicate-uuid']*2)
    def test_bad_snapshot_date_and_different_rejected_snapshot(self):
        self.refused(segment(stamp='2030-02-30T00:00:00'),'bad-snapshot')
        bad=segment(1,stamp='2030-01-04T00:00:00').replace('urn:uuid:'+FIX,'bad')
        with self.assertRaisesRegex(ValueError,'mixed'):self.read(document(segment()+bad))
    def test_late_xml_error_and_dtd_never_return_partial(self):
        for text in (sample()+'trailing','<!DOCTYPE x>'+sample(),sample()[:-8]):
            with self.assertRaises(ValueError):self.read(text)
    def test_schema_not_guessed_from_unsupported_members(self):
        with self.assertRaisesRegex(ValueError,'schema'):self.read(document(segment(),version='5.1'))
        with self.assertRaisesRegex(ValueError,'no supported'):self.read(document('<m:hasMember><a:Route/></m:hasMember>'))
    def test_note_exact_4000_characters_and_one_over(self):
        p=self.fact(segment(av=availability(annotations=note('X'*4000))));self.assertEqual(len(p['availability'][0]['notes'][0]['texts'][0]['text']),4000)
        with self.assertRaises(ValueError):self.read(document(segment(av=availability(annotations=note('X'*4001)))))
    def test_conflicting_note_languages_refuse_identity(self):
        s=segment(av=availability(annotations=note())).replace('<a:LinguisticNote>','<a:LinguisticNote xml:lang="fra">');self.refused(s,'bad-values')
    def test_exact_input_characters_and_one_more(self):
        text=sample()
        with patch.object(R,'MAX_CHARS',len(text)):self.assertTrue(self.read(text)['segments'])
        with patch.object(R,'MAX_CHARS',len(text)-1):
            with self.assertRaises(ValueError):self.read(text)
    def test_exact_output_bound_for_kept_and_rejected(self):
        for text in (sample(),document(segment().replace('urn:uuid:'+FIX,'bad'))):
            expected=self.read(text);size=len(encoded(expected))
            with patch.object(R,'MAX_OUTPUT_CHARS',size):self.assertEqual(self.read(text),expected)
            with patch.object(R,'MAX_OUTPUT_CHARS',size-1):
                with self.assertRaisesRegex(ValueError,'output bound'):self.read(text)
    def test_fact_budget_still_charges_later_rejected_subtrees(self):
        text=document(segment(extra=value('length','bad')));self.assertTrue(self.read(text)['rejected'])
        with patch.object(R,'MAX_FACT_CHARS',100):
            with self.assertRaisesRegex(ValueError,'JSON bound'):self.read(text)
    def test_actual_5000_members_and_5001(self):
        unsupported='<m:hasMember><a:Route/></m:hasMember>';text=document(segment()+unsupported*4999);d=self.read(text);self.assertEqual(d['stats']['features'],5000);self.assertEqual(d['stats']['unsupported_features'],4999)
        with self.assertRaisesRegex(ValueError,'feature bound'):self.read(document(segment()+unsupported*5000))
    def test_actual_segment_64_availabilities_and_65(self):
        av=availability(layers='',sheets='');self.assertEqual(len(self.fact(segment(av=av*64))['availability']),64)
        with self.assertRaises(ValueError):self.read(document(segment(av=av*65)))
    def test_actual_layer_64_and_65_per_availability(self):
        self.assertEqual(len(self.fact(segment(av=availability(layers=layer()*64,sheets='')))['availability'][0]['layers']),64)
        with self.assertRaises(ValueError):self.read(document(segment(av=availability(layers=layer()*65))))
    def test_actual_timesheet_32_and_33(self):
        self.assertEqual(len(self.fact(segment(av=availability(sheets=sheet()*32)))['availability'][0]['timesheets']),32)
        with self.assertRaises(ValueError):self.read(document(segment(av=availability(sheets=sheet()*33))))
    def test_actual_note_64_and_65_and_translation_16_and_17(self):
        self.assertEqual(len(self.fact(segment(av=availability(annotations=note()*64)))['availability'][0]['notes']),64)
        with self.assertRaises(ValueError):self.read(document(segment(av=availability(annotations=note()*65))))
        tr='<a:translatedNote><a:LinguisticNote>'+value('lang','eng')+value('note','Invented text')+'</a:LinguisticNote></a:translatedNote>'
        for n in (16,17):
            text=document(segment(extra='<a:annotation><a:Note>'+tr*n+'</a:Note></a:annotation>'))
            if n==16:self.assertEqual(len(self.read(text)['segments'][0]['notes'][0]['texts']),16)
            else:
                with self.assertRaises(ValueError):self.read(text)
    def test_actual_columns_64_levels_256_and_cumulative_16384(self):
        text=document(''.join(column(i,levels=[('450','FL')]*256) for i in range(64)));d=self.read(text);self.assertEqual(len(d['columns']),64);self.assertEqual(d['stats']['level_values_examined'],16384)
        for text in (document(column(levels=[('450','FL')]*257)),document(''.join(column(i,levels=[]) for i in range(65)))):
            with self.assertRaises(ValueError):self.read(text)
    def test_actual_table_64_and_65(self):
        self.assertEqual(len(self.read(document(''.join(table(i) for i in range(64))))['tables']),64)
        with self.assertRaises(ValueError):self.read(document(''.join(table(i) for i in range(65))))
    def test_actual_cumulative_20000_empty_availabilities_and_one_more(self):
        av=availability(layers='',sheets='');text=document(''.join(segment(i,av=av*40) for i in range(500)));d=self.read(text);self.assertEqual(d['stats']['availability_objects_examined'],20000)
        with self.assertRaisesRegex(ValueError,'cumulative'):self.read(document(''.join(segment(i,av=av*40) for i in range(500))+segment(500,av=av)))
    def test_actual_cumulative_10000_layers_and_one_more(self):
        av=availability(layers=layer()*50,sheets='');text=document(''.join(segment(i,av=av) for i in range(200)));self.assertEqual(self.read(text)['stats']['layers_examined'],10000)
        with self.assertRaisesRegex(ValueError,'cumulative'):self.read(document(''.join(segment(i,av=av) for i in range(200))+segment(200,av=availability(layers=layer(),sheets=''))))
    def test_actual_cumulative_10000_timesheets_and_one_more(self):
        av=availability(layers='',sheets=sheet()*25);text=document(''.join(segment(i,av=av) for i in range(400)));self.assertEqual(self.read(text)['stats']['timesheets_examined'],10000)
        with self.assertRaisesRegex(ValueError,'cumulative'):self.read(document(''.join(segment(i,av=av) for i in range(400))+segment(400,av=availability(layers='',sheets=sheet()))))
    def test_actual_cumulative_10000_notes_and_one_more(self):
        av=availability(layers='',sheets='',annotations=note()*25);text=document(''.join(segment(i,av=av) for i in range(400)));self.assertEqual(self.read(text)['stats']['notes_examined'],10000)
        with self.assertRaisesRegex(ValueError,'cumulative'):self.read(document(''.join(segment(i,av=av) for i in range(400))+segment(400,av=availability(layers='',sheets='',annotations=note()))))
    def test_retained_fact_budget_not_only_final_output(self):
        text=document(segment()+segment());d=self.read(text);size=len(encoded(d))
        self.assertFalse(d['segments']);self.assertEqual(len(d['rejected']),2)
        with patch.object(R,'MAX_FACT_CHARS',size):
            with self.assertRaises(ValueError):self.read(text)

if __name__=='__main__':unittest.main()
