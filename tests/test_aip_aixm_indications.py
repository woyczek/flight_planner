"""Indication facts: explicit units, reference frames, refusal and budgets."""
import json,sys,unittest,time
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'tools'),str(ROOT/'tests')]
import aip_aixm_indications as R
import aip_aixm_points as P
from aixm_indication_fixtures import indication,document,sample,nil,FIX,STATION
class Indications(unittest.TestCase):
    def read(self,text=None):return R.read(document(indication()) if text is None else text)
    def test_exact_contract_and_both_coherent_invented_kinds(self):
        folder=ROOT/'tests/fixtures/aixm_indications';text=(folder/'references.xml').read_text(encoding='utf-8');v=self.read(text);self.assertEqual(set(v),{'snapshot','indications','rejected','stats'});self.assertEqual(v['snapshot'],'2030-01-03T00:00:00Z');self.assertEqual(v['stats']['features'],4);self.assertEqual(v['stats']['unsupported_features'],2);self.assertEqual(len(v['indications']),2);self.assertFalse(v['rejected']);self.assertTrue(all(type(n) is int for n in v['stats'].values()))
        distance,angle=v['indications'];self.assertEqual(distance['distanceNm'],1);self.assertEqual((angle['angleDeg'],angle['trueAngleDeg'],angle['direction']),(0,0,'FROM'));self.assertEqual(distance['fixUuid'],FIX);self.assertEqual(distance['reference'],{'feature':'Navaid','uuid':STATION})
        import proc_geometry as G
        facts=P.read(text)['points'];a=next(p for p in facts if p['uuid']==STATION);b=next(p for p in facts if p['uuid']==FIX);course,nm=G.bearing_nm((a['lat'],a['lon']),(b['lat'],b['lon']));self.assertAlmostEqual(course,angle['trueAngleDeg'],places=4);self.assertLess(abs(nm-distance['distanceNm']),.01)
        refs=json.loads((folder/'sources.json').read_text(encoding='utf-8'));self.assertTrue(refs[0]['reference'].startswith('Page inventée, sur le modèle de '));self.assertTrue(refs[0]['reference'].endswith("Aucune valeur n'est réelle."))
    def test_per_kind_keys_and_no_coordinate_or_route_projection(self):
        v=self.read(sample());common={'feature','uuid','fixUuid','reference','minimumReceptionAltitudeFt','unread','sourceValues'}
        self.assertEqual(set(v['indications'][0]),common|{'distanceNm','type'});self.assertEqual(set(v['indications'][1]),common|{'angleDeg','angleType','direction','trueAngleDeg','cardinalDirection'})
        for p in v['indications']:self.assertFalse({'lat','lon','coordinates','route','status','permission'}&set(p))
    def test_namespace_prefix_is_not_a_publisher_identifier(self):
        text=document(indication()).replace('xmlns:a=','xmlns:other=').replace('<a:','<other:').replace('</a:','</other:');self.assertEqual(self.read(text),self.read())
    def test_unsupported_schema_and_wrong_feature_are_explicit_refusals(self):
        for text in (document(indication(),version='5.1'),document()):
            with self.assertRaises(ValueError):self.read(text)
    def test_distance_units_and_source_values_are_preserved(self):
        for value,unit in [('1','NM'),('1852','M'),('1.852','KM')]:
            p=self.read(document(indication(value=value,unit=unit)))['indications'][0];self.assertEqual(p['distanceNm'],1);self.assertEqual(p['sourceValues']['distance'],{'value':value,'uom':unit,'nilReason':None})
    def test_missing_or_unknown_distance_unit_is_not_inferred(self):
        for unit in (None,'FT','unknown'):
            p=self.read(document(indication(unit=unit)))['indications'][0];self.assertIsNone(p['distanceNm']);self.assertIn('distance-unit',p['unread']);self.assertEqual(p['sourceValues']['distance']['value'],'1')
    def test_distance_type_is_not_assumed_dme(self):
        for kind in (None,'DME','GEODETIC','OTHER'):
            p=self.read(document(indication(distance_type=kind)))['indications'][0];self.assertEqual(p['type'],kind);self.assertFalse(p['unread'])
    def test_no_direction_default_or_magnetic_to_true_conversion(self):
        p=self.read(document(indication(kind='AngleIndication',angle='91.5',angle_type='MAG',direction=None,true_angle=None)))['indications'][0];self.assertEqual(p['angleDeg'],91.5);self.assertEqual(p['angleType'],'MAG');self.assertIsNone(p['direction']);self.assertIsNone(p['trueAngleDeg']);self.assertFalse(p['unread'])
    def test_to_from_and_radial_heading_semantics_are_kept_separate(self):
        for direction in ('TO','FROM','OTHER'):
            p=self.read(document(indication(kind='AngleIndication',angle='270',angle_type='RDL',direction=direction,true_angle='273')))['indications'][0];self.assertEqual((p['direction'],p['angleType'],p['trueAngleDeg']),(direction,'RDL',273));self.assertEqual(p['angleDeg'],270)
    def test_all_standard_bearing_and_cardinal_codes_are_facts(self):
        for bearing in R.BEARINGS:
            p=self.read(document(indication(kind='AngleIndication',angle_type=bearing)))['indications'][0];self.assertEqual(p['angleType'],bearing)
        for cardinal in R.CARDINALS:
            p=self.read(document(indication(kind='AngleIndication',cardinal=cardinal)))['indications'][0];self.assertEqual(p['cardinalDirection'],cardinal)
    def test_degrees_are_fixed_by_the_typed_field_not_a_bare_pdf_number(self):
        for value,accepted in [('0',True),('359.999',True),('360',False),('-1',False),('NaN',False),('Inf',False)]:
            p=self.read(document(indication(kind='AngleIndication',angle=value)))['indications'][0];self.assertEqual(p['angleDeg'] is not None,accepted)
        text=indication(kind='AngleIndication').replace('<a:angle>','<a:angle uom="RAD">');p=self.read(document(text))['indications'][0];self.assertIsNone(p['angleDeg']);self.assertIn('angle-unit',p['unread'])
    def test_printed_unknown_enums_remain_unknown_with_source_cell(self):
        for name,value,label in [('angleType','GRID','angle-type'),('indicationDirection','SIDEWAYS','angle-direction'),('cardinalDirection','UP','cardinal-direction')]:
            text=indication(kind='AngleIndication');start='<a:'+name+'>';end='</a:'+name+'>';a=text.index(start)+len(start);b=text.index(end,a);text=text[:a]+value+text[b:];p=self.read(document(text))['indications'][0];self.assertIn(label,p['unread']);self.assertEqual(p['sourceValues'][name]['value'],value)
    def test_numeric_unknown_range_and_nil_are_not_replaced_by_zero(self):
        for value in ('NaN','-1','20001','1e2'):
            p=self.read(document(indication(value=value)))['indications'][0];self.assertIsNone(p['distanceNm']);self.assertIn('distance-value',p['unread'])
        p=self.read(document(indication(value=None)))['indications'][0];self.assertIsNone(p['distanceNm']);self.assertFalse(p['unread']);self.assertEqual(self.read(document(indication(value='0')))['indications'][0]['distanceNm'],0)
    def test_minimum_reception_altitude_requires_explicit_ft_or_m(self):
        for value,unit,expected in [('1000','FT',1000),('304.8','M',1000),('-100','FT',-100),('100','FL',None)]:
            text=indication().replace(nil('minimumReceptionAltitude'),'<a:minimumReceptionAltitude uom="'+unit+'">'+value+'</a:minimumReceptionAltitude>');p=self.read(document(text))['indications'][0];self.assertEqual(p['minimumReceptionAltitudeFt'],expected)
    def test_reference_choice_is_typed_without_fetch_or_alias(self):
        p=self.read(document(indication(choice='pointChoice_fixDesignatedPoint')))['indications'][0];self.assertEqual(p['reference'],{'feature':'DesignatedPoint','uuid':STATION})
    def test_external_missing_or_competing_references_refuse_the_identity(self):
        for text in (indication().replace('urn:uuid:'+FIX,'https://invalid.example/fix'),indication().replace('<a:fix x:href="urn:uuid:'+FIX+'"/>',''),indication().replace('</a:DistanceIndicationTimeSlice>','<a:pointChoice_navaidSystem x:href="urn:uuid:'+STATION+'"/></a:DistanceIndicationTimeSlice>')):
            v=self.read(document(text));self.assertFalse(v['indications']);self.assertEqual(v['rejected'][0]['reason'],'bad-reference')
        v=self.read(document(indication(choice='pointChoice_airportReferencePoint')));self.assertEqual(v['rejected'][0]['reason'],'unsupported-reference')
    def test_duplicate_uuid_never_repairs_a_refused_occurrence(self):
        text=indication()+indication().replace('urn:uuid:'+FIX,'bad-reference');v=self.read(document(text));self.assertFalse(v['indications']);self.assertEqual([p['reason'] for p in v['rejected']],['duplicate-uuid']*2)
    def test_ambiguous_identifier_cannot_repair_another_occurrence(self):
        uuid='33333333-3333-4333-8333-000000000000';bad=indication(1).replace('<a:timeSlice>','<g:identifier codeSpace="urn:uuid:">'+uuid+'</g:identifier><a:timeSlice>');v=self.read(document(indication()+bad));self.assertFalse(v['indications']);self.assertEqual([p['reason'] for p in v['rejected']],['duplicate-uuid']*2)
    def test_nil_reason_and_unknown_attributes_are_accounted_for(self):
        p=self.read(document(indication(value=None)))['indications'][0];self.assertEqual(p['sourceValues']['distance']['nilReason'],'unknown')
        text=indication().replace('<a:distance ','<a:distance unknown="meaning" ');self.assertEqual(self.read(document(text))['rejected'][0]['reason'],'bad-values')
    def test_distinct_indication_identities_for_same_pair_are_not_averaged(self):
        v=self.read(document(indication()+indication(1,value='2')));self.assertEqual([p['distanceNm'] for p in v['indications']],[1,2])
    def test_duplicate_scalar_or_nil_with_printed_text_refuses(self):
        for text in (indication().replace('</a:distance>','</a:distance><a:distance uom="NM">2</a:distance>'),indication().replace('<a:distance uom="NM">','<a:distance xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" xsi:nil="true" uom="NM">')):
            v=self.read(document(text));self.assertEqual(v['rejected'][0]['reason'],'bad-values')
    def test_unclassified_fields_are_not_silently_discarded(self):
        text=indication().replace('</a:DistanceIndicationTimeSlice>','<a:annotation>Uninterpreted condition</a:annotation></a:DistanceIndicationTimeSlice>');self.assertEqual(self.read(document(text))['rejected'][0]['reason'],'unsupported-field')
    def test_snapshot_dates_are_not_the_download_or_clock(self):
        for stamp in ('2030-02-30T00:00:00Z','2030-01-03','today'):
            v=self.read(document(indication(stamp=stamp)));self.assertIsNone(v['snapshot']);self.assertEqual(v['rejected'][0]['reason'],'bad-snapshot')
        with self.assertRaises(ValueError):self.read(document(indication()+indication(1,stamp='2030-01-04T00:00:00Z')))
    def test_rejected_feature_with_different_snapshot_also_refuses_message(self):
        bad=indication(1,stamp='2030-01-04T00:00:00Z').replace('urn:uuid:'+FIX,'broken')
        with self.assertRaisesRegex(ValueError,'mixed'):self.read(document(indication()+bad))
    def test_non_snapshot_and_ambiguous_slice_are_not_selected(self):
        v=self.read(document(indication().replace('SNAPSHOT','BASELINE')));self.assertEqual(v['rejected'][0]['reason'],'bad-snapshot')
        text=indication();a=text.index('<a:timeSlice>');b=text.index('</a:timeSlice>')+len('</a:timeSlice>');v=self.read(document(text[:b]+text[a:b]+text[b:]));self.assertEqual(v['rejected'][0]['reason'],'ambiguous-snapshot')
    def test_foreign_or_empty_slice_and_competing_validity_are_not_skipped(self):
        for extra in ('<a:timeSlice/>','<a:timeSlice><a:AngleIndicationTimeSlice/></a:timeSlice>'):
            text=indication().replace('<a:timeSlice>',extra+'<a:timeSlice>',1);self.assertEqual(self.read(document(text))['rejected'][0]['reason'],'ambiguous-snapshot')
        text=indication().replace('</g:validTime>','<g:TimePeriod/></g:validTime>');self.assertEqual(self.read(document(text))['rejected'][0]['reason'],'bad-snapshot')
    def test_source_lifetime_end_is_exclusive(self):
        period='<a:featureLifetime><g:TimePeriod><g:beginPosition>2029-01-01T00:00:00Z</g:beginPosition><g:endPosition>2030-01-03T00:00:00Z</g:endPosition></g:TimePeriod></a:featureLifetime>'
        text=indication().replace('<a:distance ',period+'<a:distance ');self.assertEqual(self.read(document(text))['rejected'][0]['reason'],'outside-lifetime')
    def test_invalid_xml_or_dtd_never_returns_partial_facts(self):
        for text in (document(indication())+'trailing','<!DOCTYPE x>'+document(indication()),document(indication()).replace('</m:hasMember>','')):
            with self.assertRaises(ValueError):self.read(text)
    def test_nil_or_retyped_feature_does_not_override_source_values(self):
        for start in ('<a:DistanceIndication>','<a:DistanceIndicationTimeSlice>'):
            text=indication().replace(start,start[:-1]+' xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" xsi:nil="true">');self.assertEqual(self.read(document(text))['rejected'][0]['reason'],'bad-values')
    def test_nil_reason_with_printed_numeric_value_is_not_silently_ignored(self):
        text=indication().replace('<a:distance ','<a:distance nilReason="unknown" ');self.assertEqual(self.read(document(text))['rejected'][0]['reason'],'bad-values')
    def test_actual_eight_million_fact_budget_stops_cumulative_expansion(self):
        long='X'*128;text=document(''.join(indication(i,kind='AngleIndication',angle=long,angle_type=long,direction=long,true_angle=long,cardinal=long) for i in range(10000)));self.assertLess(len(text),R.MAX_CHARS)
        with self.assertRaisesRegex(ValueError,'retained-fact bound'):self.read(text)
    def test_exact_output_budget_for_both_kinds_and_refused_identity(self):
        for text in (document(indication()),document(indication(kind='AngleIndication')),document(indication().replace('urn:uuid:'+FIX,'bad'))):
            expected=self.read(text);size=len(R.dump(expected))
            with patch.object(R,'MAX_OUTPUT_CHARS',size):self.assertEqual(self.read(text),expected)
            with patch.object(R,'MAX_OUTPUT_CHARS',size-1):
                with self.assertRaises(ValueError):self.read(text)
    def test_fact_budget_is_cumulative_and_charged_before_retention(self):
        text=document(indication()+indication(1));size=sum(len(R.dump(p)) for p in self.read(text)['indications'])
        with patch.object(R,'MAX_FACT_CHARS',size):self.assertEqual(len(self.read(text)['indications']),2)
        with patch.object(R,'MAX_FACT_CHARS',size-1):
            with self.assertRaisesRegex(ValueError,'retained-fact bound'):self.read(text)
    def test_actual_10000_members_then_10001(self):
        text=document(''.join(indication(i) for i in range(10000)));start=time.monotonic();self.assertEqual(len(self.read(text)['indications']),10000);self.assertLess(time.monotonic()-start,12)
        with self.assertRaisesRegex(ValueError,'feature bound'):self.read(text.replace('</m:AIXMBasicMessage>',indication(10000)+'</m:AIXMBasicMessage>'))
    def test_actual_32million_input_characters_then_one_more(self):
        text=document(indication());padding=R.MAX_CHARS-len(text)-7;text=text.replace('</m:AIXMBasicMessage>','<!--'+'x'*padding+'--></m:AIXMBasicMessage>');self.assertEqual(len(text),R.MAX_CHARS);self.assertEqual(len(self.read(text)['indications']),1)
        with self.assertRaises(ValueError):self.read(text+' ')
    def test_unknown_unit_and_scalar_bounds_do_not_escape(self):
        text=indication(unit='x'*17);self.assertEqual(self.read(document(text))['rejected'][0]['reason'],'bad-values')
        for n in (128,129):
            text=indication(kind='AngleIndication',angle_type='x'*n);v=self.read(document(text));self.assertEqual(bool(v['indications']),n==128)
if __name__=='__main__':unittest.main()
