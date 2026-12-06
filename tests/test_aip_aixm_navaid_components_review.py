"""Invented axes, exact quantities, part windows and companion time slices."""
import sys,unittest
from pathlib import Path
from unittest.mock import patch
sys.path[:0]=[str(Path(__file__).resolve().parents[1]/'tools'),str(Path(__file__).parent)]
import aip_aixm_navaid_components as R
from aip_fact_encoding import encoded
from aixm_navaid_component_fixtures import document,feature,value,lifetime

class Review(unittest.TestCase):
    def read(self,text):return R.read(document(text))
    def marks(self,r):return {v['field'] for v in r['unread']}
    def test_longitude_first_without_axis_labels_is_always_marked(self):
        for crs in R.CRS:
            r=self.read(feature(position='11 52',crs=crs))['equipment'][0];self.assertIn('position-axis-unconfirmed',self.marks(r));self.assertFalse(r['position']['axisOrderConfirmed']);self.assertEqual(r['position']['sourceCoordinates'],['11','52'])
    def test_explicit_longitude_first_refuses_owner(self):
        for where in ('<a:ElevatedPoint ','<g:pos'):
            text=feature().replace(where,where+' axisLabels="Long Lat" ');d=self.read(text);self.assertFalse(d['equipment']);self.assertEqual(d['rejected'][0]['reason'],'unsupported-crs')
    def test_explicit_latitude_first_clears_only_the_axis_warning(self):
        r=self.read(feature().replace('<g:pos>','<g:pos axisLabels="Lat Long">'))['equipment'][0];self.assertTrue(r['position']['axisOrderConfirmed']);self.assertNotIn('position-axis-unconfirmed',self.marks(r));self.assertIn('vertical-values-uninterpreted',self.marks(r))
    def test_all_supported_crs_forms_need_axis_evidence_separately(self):
        for crs in R.CRS:
            r=self.read(feature(crs=crs))['equipment'][0];self.assertFalse(r['position']['axisOrderConfirmed'])
    def test_coordinate_precision_thirteen_and_thirty_digits_is_retained_and_marked(self):
        for value_ in ('52.1234567890123','52.'+'1'*30):
            r=self.read(feature(position=value_+' 11'))['equipment'][0];self.assertEqual(r['position']['sourceCoordinates'][0],value_);self.assertTrue(r['position']['rounded']);self.assertIn('position-rounded',self.marks(r))
        self.assertEqual(self.read(feature(position='52.'+'1'*31+' 11'))['rejected'][0]['reason'],'bad-coordinate')
    def test_six_decimals_and_exact_trailing_zeroes_are_not_loss(self):
        for value_ in ('52.123456','52.1234560000000'):
            r=self.read(feature(position=value_+' 11'))['equipment'][0];self.assertFalse(r['position']['rounded']);self.assertNotIn('position-rounded',self.marks(r))
    def test_rounding_is_decimal_half_even_and_raw_text_stays_exact(self):
        r=self.read(feature(position='52.1234555 11.1234565'))['equipment'][0];self.assertEqual((r['position']['lat'],r['position']['lon']),(52.123456,11.123456));self.assertEqual(r['position']['sourceCoordinates'],['52.1234555','11.1234565'])
    def test_accuracy_in_nm_is_retained_without_invented_conversion(self):
        r=self.read(feature(accuracy='0.25',unit='NM'))['equipment'][0];self.assertEqual(r['position']['sourceValues']['horizontalAccuracy']['value'],'0.25');self.assertEqual(r['position']['sourceValues']['horizontalAccuracy']['uom'],'NM')
    def test_nine_digit_hz_and_mhz_agree_without_truncating_source(self):
        for value_,unit in (('115250000','HZ'),('115.250','MHZ')):
            r=self.read(feature(body=value('frequency',value_,unit)))['equipment'][0];self.assertEqual(r['frequencyHz'],115250000);self.assertEqual(r['sourceValues']['frequency']['value'],value_)
    def test_numeric_frequency_contract_reaches_trillion_then_refuses_one_above(self):
        r=self.read(feature(body=value('frequency','1000000000000','HZ')))['equipment'][0];self.assertIsNone(r['frequencyHz']);self.assertIn('frequency-outside-type-band',self.marks(r));self.assertEqual(r['sourceValues']['frequency']['value'],'1000000000000')
        self.assertEqual(self.read(feature(body=value('frequency','1000000000001','HZ')))['rejected'][0]['reason'],'bad-values')
    def test_type_bands_have_positive_exact_edges_and_one_outside(self):
        for kind,(low,high) in R.FREQUENCY_BANDS.items():
            for hz in (low,high):
                r=self.read(feature(kind=kind,body=value('frequency',str(hz),'HZ')))['equipment'][0];self.assertEqual(r['frequencyHz'],hz);self.assertNotIn('frequency-outside-type-band',self.marks(r))
            for hz in (low-1,high+1):
                r=self.read(feature(kind=kind,body=value('frequency',str(hz),'HZ')))['equipment'][0];self.assertIsNone(r['frequencyHz']);self.assertIn('frequency-outside-type-band',self.marks(r))
    def test_vor_one_hz_cannot_be_a_typed_radio_frequency(self):
        r=self.read(feature(body=value('frequency','1','HZ')))['equipment'][0];self.assertIsNone(r['frequencyHz']);self.assertIn('frequency-outside-type-band',self.marks(r));self.assertTrue(r['requiresReview'])
    def test_a_baseline_companion_is_counted_and_not_used_to_repair_snapshot(self):
        text=feature();a=text.index('<a:timeSlice>');b=text.index('</a:timeSlice>')+len('</a:timeSlice>');baseline=text[a:b].replace('SNAPSHOT','BASELINE').replace('52 11','53 12');text=text.replace('</a:VOR>',baseline+'</a:VOR>');r=self.read(text)['equipment'][0];self.assertEqual(r['position']['lat'],52);self.assertIn('timeSlice',self.marks(r))
    def test_ambiguous_two_snapshots_refuse_even_when_one_is_usable(self):
        text=feature();a=text.index('<a:timeSlice>');b=text.index('</a:timeSlice>')+len('</a:timeSlice>');self.assertEqual(self.read(text.replace('</a:VOR>',text[a:b]+'</a:VOR>'))['rejected'][0]['reason'],'bad-snapshot')
    def test_bad_snapshot_is_not_repaired_by_a_good_baseline(self):
        text=feature();a=text.index('<a:timeSlice>');b=text.index('</a:timeSlice>')+len('</a:timeSlice>');base=text[a:b].replace('SNAPSHOT','BASELINE');text=text.replace('52 11','NaN 11').replace('</a:VOR>',base+'</a:VOR>');self.assertFalse(self.read(text)['equipment'])
    def test_invalid_lifetime_date_has_the_lifetime_reason(self):
        for begin in ('unread','2030-02-31T00:00:00','2030-01-03T24:00:00'):
            self.assertEqual(self.read(feature(extra=lifetime(begin=begin)))['rejected'][0]['reason'],'bad-lifetime')
    def test_exact_part_envelope_and_end_cursor(self):
        d=R.read_part(document(feature()),limit=1);self.assertEqual(set(d),{'systems','equipment','rejected','stats','part'});self.assertEqual(d['part'],{'offset':0,'limit':1,'totalMembers':1,'nextOffset':None});self.assertEqual(d['stats']['selected_features'],1)
    def test_part_limits_exact_and_one_beyond(self):
        source=document(''.join(feature(i) for i in range(257)));a=R.read_part(source,limit=256);b=R.read_part(source,offset=256,limit=256);self.assertEqual(len(a['equipment']),256);self.assertEqual(a['part']['nextOffset'],256);self.assertEqual(len(b['equipment']),1);self.assertIsNone(b['part']['nextOffset'])
        with self.assertRaises(ValueError):R.read_part(source,limit=257)
    def test_parts_include_unsupported_physical_members_in_cursor(self):
        source=document(feature()+'<m:hasMember><a:Other/></m:hasMember>'+feature(1));d=R.read_part(source,offset=1,limit=1);self.assertFalse(d['equipment']);self.assertEqual(d['part']['nextOffset'],2);self.assertEqual(len(R.read_part(source,offset=2,limit=1)['equipment']),1)
    def test_duplicate_outside_part_still_invalidates_selected_record(self):
        d=R.read_part(document(feature()+feature()),offset=0,limit=1);self.assertFalse(d['equipment']);self.assertEqual(d['rejected'][0]['reason'],'duplicate-uuid')
    def test_invalid_xml_outside_part_never_returns_partial_success(self):
        with self.assertRaises(ValueError):R.read_part(document(feature())+'<broken',limit=1)
    def test_invalid_window_types_and_ranges_refuse(self):
        for args in ({'offset':True},{'offset':-1},{'offset':20001},{'limit':0},{'limit':True},{'limit':257},{'offset':2}):
            with self.assertRaises(ValueError):R.read_part(document(feature()),**args)
    def test_part_exact_json_budget_and_one_below(self):
        source=document(feature());d=R.read_part(source);size=len(encoded(d))
        for key in ('MAX_OUTPUT_CHARS','MAX_FACT_CHARS'):
            with patch.object(R,key,size):self.assertEqual(R.read_part(source),d)
            with patch.object(R,key,size-1):
                with self.assertRaises(ValueError):R.read_part(source)
    def test_decimal_coordinates_do_not_round_into_the_pole_range(self):
        for position in ('90.00000000000000000001 11','52 180.00000000000000000001'):
            self.assertEqual(self.read(feature(position=position))['rejected'][0]['reason'],'bad-coordinate')
    def test_caller_decimal_context_cannot_change_reader_result(self):
        from decimal import localcontext
        text=feature(position='52.123456789012345678901234567890 11')
        expected=self.read(text)
        with localcontext() as context:
            context.prec=4
            self.assertEqual(self.read(text),expected)
            self.assertEqual(R.read_part(document(text))['equipment'],expected['equipment'])
    def test_large_8700_record_message_replays_all_parts(self):
        source=document(''.join(feature(i) for i in range(8700)));offset=0;uuids=[]
        while offset is not None:
            d=R.read_part(source,offset=offset);self.assertFalse(d['rejected']);uuids.extend(r['uuid'] for r in d['equipment']);offset=d['part']['nextOffset']
        self.assertEqual(len(uuids),8700);self.assertEqual(len(set(uuids)),8700)

if __name__=='__main__':unittest.main()
