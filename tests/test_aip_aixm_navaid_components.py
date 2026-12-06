"""Invented navaid systems/components; no real source identities or counts."""
import ast,json,sys,unittest
from pathlib import Path
from unittest.mock import patch
sys.path[:0]=[str(Path(__file__).resolve().parents[1]/'tools'),str(Path(__file__).parent)]
import aip_aixm_navaid_components as R
from aip_fact_encoding import encoded
from aixm_navaid_component_fixtures import document,feature,component,value,lifetime

class Components(unittest.TestCase):
    def read(self,source=None):return R.read(document(feature() if source is None else source))
    def test_exact_envelope_record_position_and_source_cells(self):
        d=self.read();self.assertEqual(set(d),{'systems','equipment','rejected','stats'});r=d['equipment'][0]
        self.assertEqual(set(r),{'feature','uuid','snapshot','lifetime','sourceValues','position','components','references','frequencyHz','unread','requiresReview'})
        self.assertEqual(set(r['position']),{'lat','lon','datum','crs','sourceValues','sourceCoordinates','axisOrderConfirmed','rounded'});self.assertEqual(set(r['sourceValues']['name']),{'present','nil','value','uom','nilReason'});self.assertTrue(all(type(v)is int for v in d['stats'].values()))
    def test_all_equipment_classes_and_system_stay_distinct(self):
        d=self.read(''.join(feature(i,kind=k) for i,k in enumerate(R.FIELDS)));self.assertEqual(len(d['systems']),1);self.assertEqual(len(d['equipment']),7);self.assertFalse(d['rejected'])
    def test_explicit_positions_are_independently_expected(self):
        r=self.read(feature(position='52.1234567 -11.7654321'))['equipment'][0]['position'];self.assertEqual((r['lat'],r['lon'],r['datum']),(52.123457,-11.765432,'WGS84'))
    def test_system_and_equipment_never_share_or_borrow_positions(self):
        d=self.read(feature(0,kind='Navaid',position='52 11',extra=component(1))+feature(1,position='53 12'));self.assertEqual(d['systems'][0]['position']['lat'],52);self.assertEqual(d['equipment'][0]['position']['lat'],53);self.assertNotEqual(d['systems'][0]['uuid'],d['equipment'][0]['uuid'])
    def test_missing_position_refuses_only_owner(self):
        text=feature(1);a=text.index('<a:location>');b=text.index('</a:location>')+len('</a:location>');d=self.read(feature()+text[:a]+text[b:]);self.assertEqual(len(d['equipment']),1);self.assertEqual(d['rejected'][0]['reason'],'missing-position')
    def test_unsupported_crs_and_bad_axes_do_not_get_repaired(self):
        for crs in ('EPSG:3857','','WGS84'):
            d=self.read(feature(crs=crs));self.assertFalse(d['equipment']);self.assertEqual(d['rejected'][0]['reason'],'unsupported-crs')
        self.assertFalse(self.read(feature().replace('srsName="EPSG:4326"','srsName="EPSG:4326" axisLabels="Long Lat"'))['equipment'])
    def test_equivalent_explicit_crs_spellings_agree(self):
        text=feature().replace('<g:pos>','<g:pos srsName="urn:ogc:def:crs:EPSG::4326">');self.assertEqual(self.read(text)['equipment'][0]['position']['crs'],'EPSG:4326')
    def test_coordinate_ranges_finiteness_and_ordinate_count(self):
        for pos in ('NaN 11','91 11','52 181','52 11 500','52,1 11'):
            self.assertFalse(self.read(feature(position=pos))['equipment'])
        for pos in ('90 180','-90 -180'):
            self.assertEqual(len(self.read(feature(position=pos))['equipment']),1)
    def test_nil_missing_and_empty_values_stay_distinct(self):
        r=self.read(feature(body=value('name',None)+'<a:mobile/>'))['equipment'][0]['sourceValues'];self.assertTrue(r['name']['nil']);self.assertTrue(r['mobile']['present']);self.assertFalse(r['designator']['present'])
    def test_explicit_frequency_units_only(self):
        for v,u,expected in [('115.25','MHZ',115250000),('115250','KHZ',115250000),('115250000','HZ',115250000)]:
            r=self.read(feature(body=value('frequency',v,u)))['equipment'][0];self.assertEqual(r['frequencyHz'],expected);self.assertEqual(r['sourceValues']['frequency']['value'],v)
    def test_invalid_frequency_rejects_owner_without_guess(self):
        for v,u in [('NaN','MHZ'),('12,5','MHZ'),('-1','MHZ'),('0','HZ'),('12',None),('12','MHz'),('99999999','MHZ')]:
            d=self.read(feature()+feature(1,body=value('frequency',v,u)));self.assertEqual(len(d['equipment']),1);self.assertEqual(d['rejected'][0]['reason'],'bad-values')
    def test_nil_frequency_and_dme_channel_do_not_imply_frequency(self):
        self.assertIsNone(self.read(feature(body=value('frequency',None)))['equipment'][0]['frequencyHz'])
        r=self.read(feature(kind='DME',body=value('channel','17X')))['equipment'][0];self.assertIsNone(r['frequencyHz']);self.assertEqual(r['sourceValues']['channel']['value'],'17X')
    def test_components_retain_explicit_link_and_source_qualifiers(self):
        r=self.read(feature(kind='Navaid',extra=component(2)))['systems'][0]['components'][0];self.assertEqual(set(r),{'id','collocationGroup','providesNavigableLocation','markerPosition','equipment'});self.assertEqual(r['providesNavigableLocation']['value'],'YES');self.assertEqual(r['equipment']['uuid'],'77777777-7777-4777-8777-000000000002')
    def test_unresolved_component_does_not_get_a_resolved_flag(self):
        r=self.read(feature(kind='Navaid',extra=component()))['systems'][0];self.assertTrue(r['requiresReview']);self.assertNotIn('resolved',r['components'][0]);self.assertNotIn('equipmentPosition',r)
    def test_external_or_missing_component_link_rejects_only_system(self):
        for href in ('https://invalid.example/equipment','wrong'):
            d=self.read(feature()+feature(1,kind='Navaid',extra=component(href=href)));self.assertEqual(len(d['equipment']),1);self.assertFalse(d['systems']);self.assertEqual(d['rejected'][0]['reason'],'bad-reference')
    def test_unknown_component_child_does_not_return_partial_system(self):
        self.assertEqual(self.read(feature(kind='Navaid',extra=component(extra='<a:unknown/>')))['rejected'][0]['reason'],'unsupported-field')
    def test_airport_and_runway_references_remain_unresolved_source_links(self):
        uid='11111111-1111-4111-8111-111111111111';extra='<a:servedAirport x:href="urn:uuid:'+uid+'" x:title="Invented airport"/><a:runwayDirection x:href="urn:uuid:'+uid+'"/>'
        r=self.read(feature(kind='Navaid',extra=extra))['systems'][0];self.assertEqual(r['references']['servedAirport'][0],{'uuid':uid,'title':'Invented airport'});self.assertNotIn('icao',r)
    def test_availability_annotations_authority_extension_are_counted(self):
        extra=''.join('<a:'+v+'><a:Invented>NOTAM unknown</a:Invented></a:'+v+'>' for v in R.IGNORED);r=self.read(feature(extra=extra));self.assertEqual(r['stats']['ignored_parts'],4);self.assertEqual([x['field'] for x in r['equipment'][0]['unread'] if x['field'] in R.IGNORED],list(R.IGNORED));self.assertNotIn('operational',r['equipment'][0])
    def test_unknown_top_level_field_rejects_owner(self):
        d=self.read(feature()+feature(1,extra='<a:unrecognised/>'));self.assertEqual(len(d['equipment']),1);self.assertEqual(d['rejected'][0]['reason'],'unsupported-field')
    def test_dates_are_per_feature_and_unstated_zone_stays_unknown(self):
        d=self.read(feature()+feature(1,stamp='2030-01-04T00:00:00'));self.assertEqual(len(d['equipment']),2);self.assertIsNone(d['equipment'][1]['snapshot']['timezone'])
    def test_invalid_dates_clock_and_interpretation_reject_owner(self):
        for stamp in ('2030-02-31T00:00:00Z','2030-01-03T24:00:00','2030-01-03T23:59:60'):
            d=self.read(feature()+feature(1,stamp=stamp));self.assertEqual(len(d['equipment']),1);self.assertEqual(d['rejected'][0]['reason'],'bad-snapshot')
        self.assertFalse(self.read(feature().replace('SNAPSHOT','BASELINE'))['equipment'])
    def test_lifetime_is_retained_and_never_activated(self):
        r=self.read(feature(extra=lifetime()))['equipment'][0];self.assertEqual(r['lifetime']['endPosition']['indeterminate'],'unknown');self.assertNotIn('active',r)
    def test_bad_lifetime_is_owner_local(self):
        d=self.read(feature()+feature(1,extra=lifetime(begin='unread')));self.assertEqual(len(d['equipment']),1);self.assertEqual(len(d['rejected']),1)
    def test_duplicate_uuid_poison_all_occurrences(self):
        d=self.read(feature()+feature());self.assertFalse(d['equipment']);self.assertEqual([r['reason'] for r in d['rejected']],['duplicate-uuid']*2)
    def test_duplicate_in_unsupported_class_is_not_hidden(self):
        other=feature().replace('VOR','Unknown');self.assertFalse(self.read(feature()+other)['equipment'])
    def test_duplicate_late_after_long_comment_is_observed(self):
        self.assertFalse(self.read(feature()+'<!--'+'x'*131000+'-->'+feature())['equipment'])
    def test_wrong_code_space_and_multiple_identifiers_reject_owner(self):
        self.assertFalse(self.read(feature().replace('codeSpace="urn:uuid:"','codeSpace="invented"'))['equipment'])
        extra='<g:identifier codeSpace="urn:uuid:">11111111-1111-4111-8111-111111111111</g:identifier>'*5;d=self.read(feature()+feature(1).replace('<a:timeSlice>',extra+'<a:timeSlice>',1));self.assertEqual(len(d['equipment']),1);self.assertEqual(len(d['rejected']),1)
    def test_actual_32_components_and_one_over(self):
        self.assertEqual(len(self.read(feature(kind='Navaid',extra=''.join(component(i) for i in range(32))))['systems'][0]['components']),32)
        d=self.read(feature(kind='Navaid',extra=component()*33)+feature(1));self.assertEqual(len(d['equipment']),1);self.assertEqual(d['rejected'][0]['reason'],'resource-limit')
    def test_actual_10000_cumulative_components_and_one_over(self):
        text=''.join(feature(i,kind='Navaid',extra=''.join(component(j) for j in range(min(32,10000-i*32)))) for i in range(313));self.assertEqual(self.read(text)['stats']['components_examined'],10000)
        d=self.read(text+feature(314,kind='Navaid',extra=component()));self.assertEqual(d['rejected'][0]['reason'],'resource-limit');self.assertEqual(len(d['systems']),313)
    def test_scalar_length_at_128_and_one_more(self):
        self.assertEqual(len(self.read(feature(body=value('name','x'*128)))['equipment'][0]['sourceValues']['name']['value']),128);self.assertFalse(self.read(feature(body=value('name','x'*129)))['equipment'])
    def test_accuracy_values_and_explicit_units_are_checked(self):
        for value_,unit in [('-1','M'),('NaN','M'),('12,5','M'),('1',None),('1','OTHER')]:
            self.assertFalse(self.read(feature(accuracy=value_,unit=unit))['equipment'])
        for v in ('0','100000'):
            self.assertEqual(len(self.read(feature(accuracy=v))['equipment']),1)
    def test_duplicate_scalar_and_nil_contradiction_reject(self):
        self.assertFalse(self.read(feature(extra=value('name','Second')))['equipment']);text=feature().replace('<a:name>Invented equipment</a:name>','<a:name xmlns:i="http://www.w3.org/2001/XMLSchema-instance" i:nil="true">Invented equipment</a:name>');self.assertFalse(self.read(text)['equipment'])
    def test_actual_20000_members_and_one_over(self):
        other='<m:hasMember><a:Other/></m:hasMember>';self.assertEqual(self.read(feature()+other*19999)['stats']['features'],20000)
        with self.assertRaises(ValueError):self.read(feature()+other*20000)
    def test_input_exact_32_million_and_one_over(self):
        source=document(feature());source=source.replace('</m:AIXMBasicMessage>','<!--'+'x'*(R.MAX_CHARS-len(source)-7)+'--></m:AIXMBasicMessage>');self.assertEqual(len(source),R.MAX_CHARS);self.assertEqual(len(R.read(source)['equipment']),1)
        with self.assertRaises(ValueError):R.read(source+' ')
    def test_exact_final_and_retained_json_budget(self):
        source=document(feature());d=R.read(source);size=len(encoded(d))
        for key in ('MAX_OUTPUT_CHARS','MAX_FACT_CHARS'):
            with patch.object(R,key,size):self.assertEqual(R.read(source),d)
            with patch.object(R,key,size-1):
                with self.assertRaises(ValueError):R.read(source)
    def test_discarded_duplicate_facts_still_charge_storage(self):
        source=document(feature(body=value('name','x'*128))*2);d=R.read(source)
        with patch.object(R,'MAX_FACT_CHARS',len(encoded(d))):
            with self.assertRaises(ValueError):R.read(source)
    def test_no_supported_class_refuses_and_unknown_members_are_counted(self):
        with self.assertRaises(ValueError):self.read('<m:hasMember><a:Other/></m:hasMember>')
        self.assertEqual(self.read(feature()+'<m:hasMember><a:Other/></m:hasMember>')['stats']['unsupported_features'],1)
    def test_both_aixm_versions_and_trailing_xml_validation(self):
        for version in ('5.1','5.1.1'):self.assertEqual(len(R.read(document(feature(),version=version))['equipment']),1)
        for text in (document(feature())+'<broken','<!DOCTYPE x>'+document(feature())):
            with self.assertRaises(ValueError):R.read(text)
    def test_actual_200000_scalar_slots_and_one_beyond(self):
        text=''.join(feature(i,kind='Localizer',accuracy='-1') for i in range(9089))
        text+=feature(9090,kind='Navaid',accuracy='-1')+feature(9091,kind='Navaid',accuracy='-1')
        text+=feature(9092,kind='Navaid',extra=component(href='invalid'))
        d=self.read(text);self.assertEqual(d['stats']['scalar_slots_examined'],200000);self.assertFalse(d['systems']);self.assertFalse(d['equipment']);self.assertEqual(len(d['rejected']),9092)
        d=self.read(text+feature(9093));self.assertEqual(d['rejected'][-1]['reason'],'resource-limit')
    def test_actual_32_airport_references_and_one_over(self):
        link='<a:servedAirport x:href="urn:uuid:11111111-1111-4111-8111-111111111111"/>'
        self.assertEqual(len(self.read(feature(kind='Navaid',extra=link*32))['systems'][0]['references']['servedAirport']),32)
        self.assertEqual(self.read(feature(kind='Navaid',extra=link*33))['rejected'][0]['reason'],'resource-limit')
    def test_static_invented_fixtures_have_references(self):
        folder=Path(__file__).parent/'fixtures/aixm_navaid_components';refs=json.loads((folder/'sources.json').read_text(encoding='utf-8'));self.assertEqual({r['fixture'] for r in refs},{'systems.xml','equipment.xml'})
        for row in refs:
            self.assertTrue(row['reference'].startswith('Page inventée, sur le modèle de '));self.assertTrue(row['reference'].endswith("Aucune valeur n'est réelle."));self.assertFalse(R.read((folder/row['fixture']).read_text(encoding='utf-8'))['rejected'])
    def test_no_file_network_process_or_dynamic_execution(self):
        tree=ast.parse(Path(R.__file__).read_text(encoding='utf-8-sig'));self.assertFalse(any(isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id in ('open','eval','exec','compile','__import__') for n in ast.walk(tree)))

if __name__=='__main__':unittest.main()
