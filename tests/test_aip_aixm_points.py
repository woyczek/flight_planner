"""Pure snapshot facts: positions, identities, dates, scopes and refusal budgets."""
import copy,json,sys,time,unittest,xml.etree.ElementTree as ET
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'tools'),str(ROOT/'tests')]
import aip_aixm_points as R
from aixm_snapshot_fixtures import document,feature,navaid
class SnapshotPoints(unittest.TestCase):
    def test_exact_shape_positions_and_stored_invented_fixture(self):
        p=ROOT/'tests/fixtures/aixm_point_snapshot';v=R.read((p/'points.xml').read_text(encoding='utf-8'));self.assertEqual(set(v),{'snapshot','points','rejected','stats'});self.assertEqual(v['snapshot'],'2030-01-03T00:00:00Z');self.assertEqual(v['rejected'],[]);self.assertTrue(all(type(n) is int for n in v['stats'].values()));a,b=v['points'];self.assertEqual((a['id'],a['lat'],a['lon']),('ZORAA',55,10));self.assertEqual(b['id'],'041ZZ');self.assertAlmostEqual(b['lat'],55+1/60,places=6);self.assertEqual(b['scope']['designator'],'ZZAA');self.assertEqual(a['datum'],'WGS84');self.assertTrue(all(r['reference'].startswith('Page inventée, sur le modèle de ') and r['reference'].endswith("Aucune valeur n'est réelle.") for r in json.loads((p/'sources.json').read_text(encoding='utf-8'))))
    def test_navaid_fixture_retains_system_type_name_and_own_position(self):
        v=R.read((ROOT/'tests/fixtures/aixm_point_snapshot/navaids.xml').read_text(encoding='utf-8'));self.assertEqual([(p['feature'],p['type']) for p in v['points']],[('Navaid','VOR_DME'),('Navaid','NDB')]);self.assertEqual((v['points'][1]['lat'],v['points'][1]['lon']),(56,11))
    def test_navaid_never_borrows_a_referenced_equipment_position(self):
        text=navaid().replace('<a:location>','<a:navaidEquipment><a:NavaidComponent><a:theNavaidEquipment x:href="urn:uuid:22222222-2222-4222-8222-222222222222"/></a:NavaidComponent></a:navaidEquipment><a:location>');text=text.replace('<a:ElevatedPoint srsName="urn:ogc:def:crs:EPSG::4326"><g:pos>55.0 10.0</g:pos></a:ElevatedPoint>','');v=R.read(document(text));self.assertFalse(v['points']);self.assertEqual(v['rejected'][0]['reason'],'missing-position')
    def test_elevated_point_keeps_horizontal_fact_without_invented_vertical_datum(self):
        text=navaid().replace('</a:ElevatedPoint>','<a:elevation uom="FT">200</a:elevation></a:ElevatedPoint>');p=R.read(document(text))['points'][0];self.assertEqual(p['lat'],55);self.assertNotIn('elevation',p);self.assertNotIn('alt',p)
    def test_same_designator_in_two_feature_classes_is_not_an_identity_alias(self):
        v=R.read(document(feature(0,ident='ZAA')+navaid(1,ident='ZAA')));self.assertEqual(len(v['points']),2);self.assertEqual({p['feature'] for p in v['points']},{'Navaid','DesignatedPoint'})
    def test_uuid_collision_across_feature_classes_refuses_both(self):
        v=R.read(document(feature(0)+navaid(0)));self.assertFalse(v['points']);self.assertEqual([p['reason'] for p in v['rejected']],['duplicate-uuid']*2)
    def test_mixed_point_navaid_dates_refuse_message(self):
        with self.assertRaisesRegex(ValueError,'mixed'):R.read(document(feature()+navaid(1,stamp='2030-01-04T00:00:00Z')))
    def test_combined_vor_dme_and_its_dme_reference_point_are_distinct_facts(self):
        text=document(navaid(0,ident='ZAA')+navaid(1,ident='ZAA',position='55.001 10.001').replace('VOR_DME','DME'));v=R.read(text);self.assertEqual(len(v['points']),2);self.assertEqual({p['type'] for p in v['points']},{'VOR_DME','DME'});self.assertFalse(v['rejected'])
    def test_same_navaid_type_conflict_removes_both_and_retains_type_in_refusal(self):
        v=R.read(document(navaid(0)+navaid(1,position='55.01 10')));self.assertFalse(v['points']);self.assertEqual({p['type'] for p in v['rejected']},{'VOR_DME'})
    def test_untyped_duplicate_cannot_be_used_to_choose_a_known_navaid_type(self):
        unknown=navaid(1).replace('<a:type>VOR_DME</a:type>','');v=R.read(document(navaid(0)+unknown));self.assertFalse(v['points']);self.assertEqual(len(v['rejected']),2)
    def test_rejected_navaid_coordinate_is_not_repaired_by_duplicate(self):
        v=R.read(document(navaid(0,position='NaN 10')+navaid(1)));self.assertFalse(v['points']);self.assertEqual(len(v['rejected']),2)
    def test_namespace_prefix_and_supported_schema_version_do_not_dispatch_country(self):
        text=document().replace('xmlns:a=','xmlns:other=').replace('<a:','<other:').replace('</a:','</other:');self.assertEqual(R.read(text)['points'],R.read(document())['points']);self.assertEqual(R.read(document(version='5.1'))['points'],R.read(document())['points'])
    def test_crs_axis_order_and_supported_explicit_spelling(self):
        for crs in R.CRS:
            p=R.read(document(feature(crs=crs,position='-12.5 145.25')))['points'][0];self.assertEqual((p['lat'],p['lon']),(-12.5,145.25));self.assertEqual(p['crs'],crs)
    def test_unknown_crs_never_assumes_or_transforms_datum(self):
        for crs in ('','EPSG:4258','urn:ogc:def:crs:OGC::CRS84'):
            v=R.read(document(feature(crs=crs)));self.assertFalse(v['points']);self.assertEqual(v['rejected'][0]['reason'],'unsupported-crs')
    def test_equivalent_explicit_crs_spellings_agree_without_axis_change(self):
        text=feature(crs='EPSG:4326').replace('<g:pos>','<g:pos srsName="urn:ogc:def:crs:EPSG::4326">');p=R.read(document(text))['points'][0];self.assertEqual((p['lat'],p['lon'],p['crs']),(55,10,'EPSG:4326'))
    def test_unprintable_scalar_does_not_escape_as_an_ordinary_name(self):
        v=R.read(document(feature().replace('Invented point','Invented\u202e name')));self.assertEqual(v['rejected'][0]['reason'],'bad-values')
    def test_conflicting_crs_or_dimension_refuses_position(self):
        for attrs in ('srsName="EPSG:4258"','srsDimension="3"'):
            v=R.read(document(feature().replace('<g:pos>','<g:pos '+attrs+'>')));self.assertEqual(v['rejected'][0]['reason'],'unsupported-crs')
    def test_coordinate_ranges_finite_numbers_and_pair_count(self):
        for pos in ('NaN 10','91 10','55 181','55 10 2','1e2 10','55 -Inf','550 10'):
            v=R.read(document(feature(position=pos)));self.assertEqual(v['rejected'][0]['reason'],'bad-coordinate')
        self.assertEqual(len(R.read(document(feature(position='90 -180')))['points']),1)
    def test_position_missing_duplicated_or_external_reference_is_rejected(self):
        for text in (feature().replace('<g:pos>55.0 10.0</g:pos>',''),feature().replace('</a:Point>','<g:pos>55 10</g:pos></a:Point>'),feature().replace('<a:location>','<a:location x:href="https://invalid.example/point">').replace('<a:Point srsName="urn:ogc:def:crs:EPSG::4326"><g:pos>55.0 10.0</g:pos></a:Point>','')):
            self.assertEqual(R.read(document(text))['rejected'][0]['reason'],'missing-position')
    def test_nil_or_competing_location_is_never_used_as_a_position(self):
        for change in (lambda s:s.replace('<a:Point ','<a:Point xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" xsi:nil="true" '),lambda s:s.replace('</a:location>','<a:ElevatedPoint/></a:location>'),lambda s:s.replace('</a:Point>','<g:posList>55 10</g:posList></a:Point>')):
            self.assertFalse(R.read(document(change(feature())))['points'])
    def test_axis_and_unit_contradictions_are_rejected(self):
        for attrs in ('axisLabels="Long Lat"','uomLabels="rad rad"'):
            v=R.read(document(feature().replace('<g:pos>','<g:pos '+attrs+'>')));self.assertEqual(v['rejected'][0]['reason'],'unsupported-crs')
    def test_mixed_dates_on_an_already_rejected_identity_still_refuse_message(self):
        second=feature(1,stamp='2030-01-04T00:00:00Z',scope='ZZAA').replace('urn:uuid:11111111','bad:11111111')
        with self.assertRaisesRegex(ValueError,'mixed'):R.read(document(feature()+second))
    def test_nontext_and_unknown_schema_refuse(self):
        for value in (None,False,{},b'XML',document(version='9.9')):
            with self.assertRaises(ValueError):R.read(value)
    def test_dates_are_source_snapshots_never_current_time(self):
        for stamp in ('2030-02-30T00:00:00Z','2030-01-03','2030-01-03T00:00:00+00:00'):
            v=R.read(document(feature(stamp=stamp)));self.assertIsNone(v['snapshot']);self.assertEqual(v['rejected'][0]['reason'],'bad-snapshot')
        with self.assertRaises(ValueError):R.read(document(feature()+feature(1,stamp='2030-01-04T00:00:00Z')))
    def test_non_snapshot_and_multiple_time_slices_not_selected(self):
        v=R.read(document(feature().replace('SNAPSHOT','BASELINE')));self.assertEqual(v['rejected'][0]['reason'],'bad-identity')
        f=feature();start=f.index('<a:timeSlice>');end=f.index('</a:timeSlice>')+len('</a:timeSlice>');f=f[:end]+f[start:end]+f[end:];self.assertEqual(R.read(document(f))['rejected'][0]['reason'],'ambiguous-snapshot')
    def test_scope_keeps_published_uuid_and_does_not_invent_icao_from_title(self):
        p=R.read(document(feature(scope='ZZ1234')))['points'][0];self.assertEqual(p['scope']['designator'],'ZZ1234')
        title='urn:aixm:AirportHeliport(aixm:designator=ZZAA;name=INVENTED)';p=R.read(document(feature(scope=title)))['points'][0];self.assertIsNone(p['scope']['designator']);self.assertEqual(p['scope']['title'],title);self.assertEqual(p['scope']['uuid'],'11111111-1111-4111-8111-111111111111')
    def test_broken_scope_does_not_become_global_point(self):
        v=R.read(document(feature(scope='ZZAA').replace('urn:uuid:11111111','file:11111111')));self.assertFalse(v['points']);self.assertEqual(v['rejected'][0]['reason'],'bad-scope')
    def test_duplicate_identity_is_removed_on_every_occurrence(self):
        v=R.read(document(feature(0,ident='ZORAA')+feature(1,ident='ZORAA')));self.assertFalse(v['points']);self.assertEqual([x['reason'] for x in v['rejected']],['duplicate-identifier']*2)
        v=R.read(document(feature(0,ident='ZORAA')+feature(0,ident='ZORAB')));self.assertFalse(v['points']);self.assertEqual([x['reason'] for x in v['rejected']],['duplicate-uuid']*2)
    def test_invalid_duplicate_is_not_repaired_by_another_occurrence(self):
        v=R.read(document(feature(0,ident='ZORAA',position='99 10')+feature(1,ident='ZORAA')));self.assertFalse(v['points']);self.assertEqual(len(v['rejected']),2)
    def test_global_and_terminal_same_designator_stay_distinct(self):
        v=R.read(document(feature(0,ident='ZORAA')+feature(1,ident='ZORAA',scope='ZZAA')));self.assertEqual(len(v['points']),2);self.assertIsNone(v['points'][0]['scope']);self.assertIsNotNone(v['points'][1]['scope'])
    def test_missing_optional_name_or_type_preserves_qualified_position(self):
        nil='<a:name xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" xsi:nil="true" nilReason="unknown"/>'
        for value in ('',nil):
            v=R.read(document(feature().replace('<a:name>Invented point</a:name>',value)));self.assertIsNone(v['points'][0]['name']);self.assertEqual(v['points'][0]['lat'],55)
        v=R.read(document(feature().replace('<a:type>TERMINAL</a:type>','')));self.assertIsNone(v['points'][0]['type'])
    def test_contradictory_nil_or_duplicate_optional_field_is_not_erased(self):
        for value in ('<a:name xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" xsi:nil="true">Printed</a:name>','<a:name>First</a:name><a:name>Second</a:name>'):
            self.assertEqual(R.read(document(feature().replace('<a:name>Invented point</a:name>',value)))['rejected'][0]['reason'],'bad-values')
    def test_types_and_visual_names_do_not_grant_vfr_roles_or_routes(self):
        text=feature().replace('Invented point','Invented GPS VISUAL').replace('TERMINAL','OTHER:ADHP');p=R.read(document(text))['points'][0];self.assertEqual(p['type'],'OTHER:ADHP');self.assertNotIn('role',p);self.assertNotIn('routes',p)
    def test_unsupported_features_are_counted_not_claimed_as_points(self):
        v=R.read(document(feature()+'<m:hasMember><a:DistanceIndication/></m:hasMember>'));self.assertEqual(v['stats']['unsupported_features'],1);self.assertEqual(v['stats']['features'],2)
        with self.assertRaises(ValueError):R.read(document('<m:hasMember><a:Route/></m:hasMember>'))
    def test_lifetime_at_snapshot_exclusive_end_and_unknown_future(self):
        def period(end):return '<a:featureLifetime><g:TimePeriod><g:beginPosition>2029-01-01T00:00:00Z</g:beginPosition>'+end+'</g:TimePeriod></a:featureLifetime>'
        for end,expected in [('<g:endPosition>2030-01-03T00:00:00Z</g:endPosition>',0),('<g:endPosition indeterminatePosition="unknown"/>',1)]:
            text=feature().replace('<a:designator>',period(end)+'<a:designator>');self.assertEqual(len(R.read(document(text))['points']),expected)
    def test_dtd_entities_and_bad_xml_raise_only_value_error(self):
        for text in ('<!DOCTYPE root [<!ENTITY x "expanded">]>'+document(),document().replace('</a:name>',''),'<bad/>',document().replace('xmlns:g=','xmlns:notg=')):
            with self.assertRaises(ValueError):R.read(text)
    def test_duplicate_xml_identity_refuses_whole_message(self):
        text=document(feature()+feature(1)).replace('<a:Point ','<a:Point g:id="same" ')
        with self.assertRaises(ValueError):R.read(text)
    def test_scalar_field_limit_and_one_more(self):
        for n,accepted in ((128,True),(129,False)):
            v=R.read(document(feature().replace('Invented point','x'*n)));self.assertEqual(bool(v['points']),accepted)
    def test_exact_output_limit_and_one_under_including_rejections(self):
        for text in (document(),document(feature(position='999 10'))):
            v=R.read(text);size=len(R.dump(v))
            with patch.object(R,'MAX_OUTPUT_CHARS',size):self.assertEqual(R.read(text),v)
            with patch.object(R,'MAX_OUTPUT_CHARS',size-1):
                with self.assertRaises(ValueError):R.read(text)
    def test_actual_20000_features_then_20001(self):
        text=document(''.join(feature(i) for i in range(20000)));start=time.monotonic();self.assertEqual(len(R.read(text)['points']),20000);self.assertLess(time.monotonic()-start,12)
        with self.assertRaisesRegex(ValueError,'feature bound'):R.read(text.replace('</m:AIXMBasicMessage>',feature(20000)+'</m:AIXMBasicMessage>'))
    def test_actual_32million_input_characters_and_one_more(self):
        text=document();padding=R.MAX_CHARS-len(text)-7;text=text.replace('</m:AIXMBasicMessage>','<!--'+'x'*padding+'--></m:AIXMBasicMessage>');self.assertEqual(len(text),R.MAX_CHARS);self.assertTrue(R.read(text)['points'])
        with self.assertRaises(ValueError):R.read(text+' ')
    def test_actual_xml_depth_40_and_41(self):
        for depth,accepted in ((40,True),(41,False)):
            metadata='<a:messageMetadata>'+'<a:layer>'*(depth-2)+'</a:layer>'*(depth-2)+'</a:messageMetadata>';text=document(metadata=metadata)
            if accepted:self.assertTrue(R.read(text)['points'])
            else:
                with self.assertRaisesRegex(ValueError,'complexity bound'):R.read(text)
    def test_actual_400000_nodes_and_one_more(self):
        text=document(metadata='<a:messageMetadata/>');baseline=sum(1 for _ in ET.fromstring(text).iter());pad='<a:note/>'*(R.MAX_NODES-baseline);text=text.replace('<a:messageMetadata/>','<a:messageMetadata>'+pad+'</a:messageMetadata>');self.assertTrue(R.read(text)['points'])
        with self.assertRaisesRegex(ValueError,'complexity bound'):R.read(text.replace('</a:messageMetadata>','<a:note/></a:messageMetadata>'))
if __name__=='__main__':unittest.main()
