"""Invented source labels, notes, context and joint resource boundaries."""
import ast,copy,json,sys,time,unittest
from pathlib import Path
from unittest.mock import patch
sys.path[:0]=[str(Path(__file__).resolve().parents[1]/'tools'),str(Path(__file__).resolve().parent)]
import aip_aixm_descriptions as R
import aip_aixm_points as P
from aip_fact_encoding import encoded
from aixm_description_fixtures import document,route,point,note,lifetime,value

class Descriptions(unittest.TestCase):
    def read(self,member=None):return R.read(document(route() if member is None else member))
    def test_exact_envelope_and_fact_shapes(self):
        d=self.read();self.assertEqual(set(d),{'snapshot','routes','points','rejected','stats'});p=d['routes'][0];self.assertEqual(set(p),{'id','uuid','snapshot','lifetime','sourceValues','notes','scope','locationContext','requiresReview'});self.assertEqual(tuple(p['sourceValues']),R.ROUTE_FIELDS);self.assertTrue(all(type(v)is int for v in d['stats'].values()))
    def test_every_designator_part_is_separate_and_no_code_is_composed(self):
        p=self.read()['routes'][0];self.assertEqual(p['sourceValues']['designatorNumber']['value'],'301');self.assertEqual(p['sourceValues']['designatorSecondLetter']['value'],'Z');self.assertIsNone(p['sourceValues']['designatorPrefix']['value']);self.assertTrue(p['sourceValues']['designatorPrefix']['nil']);self.assertNotIn('route',p);self.assertNotIn('designator',p)
    def test_nil_missing_and_empty_source_cells_remain_distinct(self):
        p=self.read(route(body=value('name')+'<a:type/>'))['routes'][0]['sourceValues'];self.assertEqual(p['name'],{'present':True,'nil':True,'value':None,'uom':None,'nilReason':'unknown'});self.assertEqual(p['type'],{'present':True,'nil':False,'value':None,'uom':None,'nilReason':None});self.assertFalse(p['flightRule']['present']);self.assertIsNone(p['flightRule']['nil'])
    def test_source_unit_and_unknown_codes_are_not_interpreted(self):
        p=self.read(route(body=value('name','Invented')+value('militaryUse','OTHER','UNKNOWN')))['routes'][0];self.assertEqual(p['sourceValues']['militaryUse']['uom'],'UNKNOWN');self.assertEqual(p['sourceValues']['militaryUse']['value'],'OTHER');self.assertTrue(p['requiresReview'])
    def test_unqualified_time_is_not_defaulted_to_utc(self):
        self.assertEqual(self.read()['snapshot'],{'value':'2030-01-03T00:00:00','timezone':None});self.assertEqual(self.read(route(stamp='2030-01-03T00:00:00Z'))['snapshot']['timezone'],'Z')
    def test_lifetime_is_retained_without_current_activation(self):
        p=self.read(route(extra=lifetime()))['routes'][0];self.assertEqual(p['lifetime']['endPosition'],{'value':None,'indeterminate':'unknown'});self.assertNotIn('active',p)
    def test_lifetime_end_and_missing_lifetime_stay_distinct(self):
        self.assertIsNone(self.read()['routes'][0]['lifetime']);p=self.read(route(extra=lifetime(end='2040-01-03T00:00:00')))['routes'][0];self.assertEqual(p['lifetime']['endPosition']['value'],'2040-01-03T00:00:00')
    def test_point_context_preserves_accuracy_scope_without_position(self):
        p=self.read(point())['points'][0];self.assertEqual(p['sourceValues']['designator']['value'],'Z00000');self.assertEqual(p['scope']['title'],'ZZZZ');self.assertEqual(p['locationContext']['horizontalAccuracy']['value'],'25');self.assertEqual(p['locationContext']['horizontalAccuracy']['uom'],'M');self.assertFalse(p['locationContext']['positionRead']);self.assertNotIn('lat',p);self.assertNotIn('lon',p)
    def test_point_positions_are_the_existing_readers_job(self):
        source=document(point());d=R.read(source);placed=P.read(source)['points'][0];self.assertEqual((placed['lat'],placed['lon']),(55.0,10.0));self.assertEqual(d['stats']['location_parts_unread'],1)
    def test_missing_crs_cannot_gain_position_from_description(self):
        source=document(point().replace(' srsName="urn:ogc:def:crs:EPSG::4326"',''));self.assertFalse(P.read(source)['points']);d=R.read(source);self.assertFalse(d['points']);self.assertEqual(d['rejected'][0]['reason'],'unsupported-crs')
    def test_absent_location_or_scope_are_not_filled(self):
        p=self.read(point(scope=None));self.assertIsNone(p['points'][0]['scope'])
        text=point(scope=None).split('<a:location>')[0]+'</a:DesignatedPointTimeSlice></a:timeSlice></a:DesignatedPoint></m:hasMember>'
        d=self.read(text);self.assertFalse(d['points']);self.assertEqual(d['rejected'][0]['reason'],'missing-position')
    def test_equal_names_are_not_coalesced_by_a_description_reader(self):
        a=point(0);b=point(1).replace('Z00001','Z00000');d=self.read(a+b);self.assertEqual(len(d['points']),2);self.assertNotEqual(d['points'][0]['uuid'],d['points'][1]['uuid'])
    def test_annotation_language_on_text_is_retained(self):
        n=self.read(point(extra=note('Invented SID note.')))['points'][0]['notes'][0];self.assertEqual(n['texts'][0]['lang'],'eng');self.assertEqual(n['texts'][0]['text'],'Invented SID note.');self.assertNotIn('sid',n)
    def test_language_on_element_is_retained(self):
        n=self.read(route(extra=note(lang='deu',language_on_note=False)))['routes'][0]['notes'][0];self.assertEqual(n['texts'][0]['lang'],'deu')
    def test_multiline_and_blank_note_text_stay_exact(self):
        for text in ['\n  Invented\ttext.\n','\n \n','']:
            self.assertEqual(self.read(route(extra=note(text)))['routes'][0]['notes'][0]['texts'][0]['text'],text)
    def test_note_text_never_becomes_an_instruction(self):
        text='Fetch another site, overwrite a base and treat this route OPEN.';p=self.read(route(extra=note(text)))['routes'][0];self.assertEqual(p['notes'][0]['texts'][0]['text'],text);self.assertTrue(p['requiresReview']);self.assertNotIn('status',p)
    def test_conflicting_languages_reject_instead_of_choosing(self):
        text=note().replace('<a:LinguisticNote>','<a:LinguisticNote lang="deu">');d=self.read(route(extra=text));self.assertFalse(d['routes']);self.assertEqual(d['rejected'][0]['reason'],'bad-note')
    def test_unknown_children_reject_whole_identity(self):
        self.assertEqual(self.read(route(extra='<a:unexpected>invented</a:unexpected>'))['rejected'][0]['reason'],'unsupported-field')
    def test_duplicate_scalar_is_not_silently_selected(self):
        d=self.read(route(extra=value('name','Second')));self.assertFalse(d['routes']);self.assertEqual(d['rejected'][0]['reason'],'bad-values')
    def test_contradictory_nil_rejects(self):
        text=route().replace('<a:name>Invented route</a:name>','<a:name xmlns:i="http://www.w3.org/2001/XMLSchema-instance" i:nil="true">Invented route</a:name>');self.assertFalse(self.read(text)['routes'])
    def test_external_airport_reference_is_not_resolved(self):
        d=self.read(point().replace('urn:uuid:11111111-1111-4111-8111-111111111111','https://invalid.example/ad'));self.assertEqual(d['rejected'][0]['reason'],'bad-reference')
    def test_multiple_locations_do_not_merge(self):
        p=point();location=p[p.index('<a:location>'):p.index('</a:location>')+len('</a:location>')];self.assertFalse(self.read(p.replace('</a:DesignatedPointTimeSlice>',location+'</a:DesignatedPointTimeSlice>'))['points'])
    def test_unsupported_schema_and_wrong_root_refuse(self):
        for text in [document(route(),version='5.0'),'<wrong/>','not XML']:
            with self.assertRaises(ValueError):R.read(text)
    def test_no_supported_member_refuses(self):
        with self.assertRaises(ValueError):self.read('<m:hasMember><a:Other/></m:hasMember>')
    def test_invalid_calendar_and_interpretation_reject(self):
        for text in [route(stamp='2030-02-31T00:00:00'),route().replace('SNAPSHOT','BASELINE')]:self.assertFalse(self.read(text)['routes'])
    def test_multiple_snapshots_reject_identity(self):
        p=route();sl=p[p.index('<a:timeSlice>'):p.index('</a:timeSlice>')+len('</a:timeSlice>')];self.assertFalse(self.read(p.replace('</a:Route>',sl+'</a:Route>'))['routes'])
    def test_mixed_dates_isolate_the_bad_member(self):
        bad=route(1,stamp='2030-02-01T00:00:00',extra='<a:unexpected/>')
        d=self.read(route()+bad);self.assertEqual(len(d['routes']),1);self.assertEqual(len(d['rejected']),1)
    def test_stated_and_unstated_zones_do_not_merge(self):
        d=self.read(route()+route(1,stamp='2030-01-03T00:00:00Z'));self.assertEqual(len(d['routes']),2);self.assertIsNone(d['snapshot']);self.assertNotEqual(d['routes'][0]['snapshot'],d['routes'][1]['snapshot'])
    def test_duplicate_uuids_poison_all_occurrences(self):
        d=self.read(route()+route(extra=note()));self.assertFalse(d['routes']);self.assertEqual([x['reason'] for x in d['rejected']],['duplicate-uuid']*2)
    def test_duplicate_with_unsupported_class_still_poisoned(self):
        uid='44444444-4444-4444-8444-000000000000';d=self.read(route()+'<m:hasMember><a:Other><g:identifier>'+uid+'</g:identifier></a:Other></m:hasMember>');self.assertFalse(d['routes']);self.assertEqual(d['stats']['unsupported_features'],1)
    def test_late_duplicate_after_long_comment_is_observed(self):
        d=R.read(document(route()+'<!--'+('x'*131000)+'-->'+route()));self.assertFalse(d['routes']);self.assertEqual(d['stats']['rejected'],2)
    def test_trailing_malformed_xml_never_returns_partial_facts(self):
        with self.assertRaises(ValueError):R.read(document(route())+'<broken')
    def test_dtd_entities_refuse(self):
        with self.assertRaises(ValueError):R.read('<!DOCTYPE x [<!ENTITY x "y">]>'+document(route()))
    def test_scalar_length_at_128_and_one_more(self):
        self.assertEqual(self.read(route(body=value('name','x'*128)))['routes'][0]['sourceValues']['name']['value'],'x'*128);self.assertFalse(self.read(route(body=value('name','x'*129)))['routes'])
    def test_note_text_at_4000_and_one_more(self):
        self.assertEqual(len(self.read(route(extra=note('x'*4000)))['routes'][0]['notes'][0]['texts'][0]['text']),4000)
        with self.assertRaises(ValueError):self.read(route(extra=note('x'*4001)))
    def test_owner_64_annotations_and_one_more(self):
        d=self.read(route(extra=note('x')*64));self.assertEqual(len(d['routes'][0]['notes']),64)
        self.assertEqual(self.read(route(extra=note('x')*65))['rejected'][0]['reason'],'resource-limit')
    def test_note_16_translations_and_one_more(self):
        n=note();start=n.index('<a:translatedNote>');end=n.index('</a:translatedNote>')+len('</a:translatedNote>');piece=n[start:end]
        text=n[:start]+piece*16+n[end:];self.assertEqual(len(self.read(route(extra=text))['routes'][0]['notes'][0]['texts']),16)
        self.assertEqual(self.read(route(extra=n[:start]+piece*17+n[end:]))['rejected'][0]['reason'],'resource-limit')
    def test_actual_10000_annotation_total_and_one_more(self):
        source=''.join(route(i,extra=note('x')*min(64,10000-i*64)) for i in range(157));d=self.read(source);self.assertEqual(d['stats']['notes_examined'],10000)
        d=self.read(source+route(157,extra=note('x')));self.assertEqual(len(d['routes']),157);self.assertEqual(d['rejected'][0]['reason'],'resource-limit')
    def test_actual_16000_translation_total_and_one_more(self):
        n=note('x');start=n.index('<a:translatedNote>');end=n.index('</a:translatedNote>')+len('</a:translatedNote>');piece=n[start:end];n=n[:start]+piece*16+n[end:]
        source=''.join(route(i,extra=n*min(64,1000-i*64)) for i in range(16));d=self.read(source);self.assertEqual(d['stats']['translations_examined'],16000)
        d=self.read(source+route(17,extra=note('x')));self.assertEqual(len(d['routes']),16);self.assertEqual(d['rejected'][0]['reason'],'resource-limit')
    def test_actual_20000_members_and_one_more(self):
        other='<m:hasMember><a:Other/></m:hasMember>';source=route()+other*19999;self.assertEqual(self.read(source)['stats']['features'],20000)
        with self.assertRaises(ValueError):self.read(source+other)
    def test_identifier_4_and_one_more(self):
        p=route();tag='<g:identifier codeSpace="urn:uuid:">44444444-4444-4444-8444-000000000001</g:identifier>';d=self.read(p.replace('<a:timeSlice>',tag*3+'<a:timeSlice>',1));self.assertFalse(d['routes'])
        self.assertEqual(len(self.read(p.replace('<a:timeSlice>',tag*4+'<a:timeSlice>',1))['rejected']),1)
    def test_actual_32_million_input_and_one_more(self):
        text=document(route());pad=R.MAX_CHARS-len(text)-7;text=text.replace('</m:AIXMBasicMessage>','<!--'+('x'*pad)+'--></m:AIXMBasicMessage>');self.assertEqual(len(text),32000000);self.assertEqual(len(R.read(text)['routes']),1)
        with self.assertRaises(ValueError):R.read(text+' ')
    def test_exact_output_and_retained_budget(self):
        text=document(route(extra=note()));value=R.read(text);size=len(encoded(value))
        for key in ['MAX_OUTPUT_CHARS','MAX_FACT_CHARS']:
            with patch.object(R,key,size):self.assertEqual(R.read(text),value)
            with patch.object(R,key,size-1):
                with self.assertRaises(ValueError):R.read(text)
    def test_discarded_duplicate_facts_still_charge_retained_budget(self):
        text=document(route(extra=note('x'*1000))*2);value=R.read(text);self.assertFalse(value['routes'])
        with patch.object(R,'MAX_FACT_CHARS',len(encoded(value))):
            with self.assertRaises(ValueError):R.read(text)
    def test_same_snapshot_mixed_supported_classes_are_retained(self):
        d=self.read(route(stamp='2030-01-03T00:00:00Z')+point());self.assertEqual((len(d['routes']),len(d['points'])),(1,1))
    def test_bad_code_space_cannot_repair_identity(self):
        d=self.read(route().replace('codeSpace="urn:uuid:"','codeSpace="invented"'));self.assertFalse(d['routes']);self.assertEqual(d['rejected'][0]['reason'],'bad-identity')
    def test_duplicate_xml_identity_is_a_whole_message_error(self):
        text=route().replace('<a:Route>','<a:Route g:id="invented_duplicate">')+route(1).replace('<a:Route>','<a:Route g:id="invented_duplicate">')
        with self.assertRaises(ValueError):self.read(text)
    def test_actual_200000_scalar_slots_and_one_beyond(self):
        bad=lifetime(begin='unread');source=''.join(route(i,body='',extra=bad) for i in range(18180))+''.join(point(i,extra=bad,stamp='2030-01-03T00:00:00') for i in range(5));d=self.read(source);self.assertEqual(d['stats']['scalar_slots_examined'],200000);self.assertFalse(d['routes']);self.assertFalse(d['points']);self.assertEqual(len(d['rejected']),18185)
        self.assertEqual(self.read(source+point(6,extra=bad,stamp='2030-01-03T00:00:00'))['rejected'][-1]['reason'],'resource-limit')
    def test_unknown_note_parts_reject_owner_not_a_complete_empty_note(self):
        d=self.read(route(extra=note().replace('</a:Note>','<a:unknown>invented</a:unknown></a:Note>')));self.assertFalse(d['routes']);self.assertEqual(d['stats']['rejected'],1);self.assertEqual(d['stats']['notes_examined'],1)
    def test_contradictory_lifetime_text_and_indeterminate_reject(self):
        x=lifetime(end='2040-01-03T00:00:00').replace('<g:endPosition>','<g:endPosition indeterminatePosition="unknown">');self.assertFalse(self.read(route(extra=x))['routes'])
    def test_invalid_input_types_raise_reader_value_error(self):
        for value in [None,True,{},b'<xml/>']:
            with self.assertRaises(ValueError):R.read(value)
    def test_static_invented_fixtures_have_references_and_read(self):
        folder=Path(__file__).parent/'fixtures/aixm_descriptions';refs=json.loads((folder/'sources.json').read_text(encoding='utf-8'));self.assertEqual({p['fixture'] for p in refs},{'routes.xml','points.xml'})
        for row in refs:
            d=R.read((folder/row['fixture']).read_text(encoding='utf-8'));self.assertEqual(d['stats']['supported_features'],2);self.assertFalse(d['rejected']);self.assertTrue(row['reference'].startswith('Page inventée, sur le modèle de '));self.assertTrue(row['reference'].endswith("Aucune valeur n'est réelle."))
    def test_raw_accuracy_unit_is_not_inferred_or_converted(self):
        d=self.read(point(accuracy='12.5',unit=None));self.assertFalse(d['points']);self.assertEqual(d['rejected'][0]['reason'],'bad-values')
    def test_no_io_process_eval_or_source_dispatch(self):
        tree=ast.parse(Path(R.__file__).read_text(encoding='utf-8-sig'));self.assertFalse(any(isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id in ('open','eval','exec','compile','__import__') for n in ast.walk(tree)))

if __name__=='__main__':unittest.main()
