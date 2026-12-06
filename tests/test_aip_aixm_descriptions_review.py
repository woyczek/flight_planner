"""Invented paired proofs for owner-local description validation."""
import sys,unittest
from pathlib import Path
from unittest.mock import patch
sys.path[:0]=[str(Path(__file__).resolve().parents[1]/'tools'),str(Path(__file__).parent)]
import aip_aixm_descriptions as R
from aixm_description_fixtures import document,route,point,note,value

class Review(unittest.TestCase):
    def read(self,text):return R.read(document(text))
    def test_route_availability_extension_and_formed_are_counted(self):
        d=self.read(route(extra='<a:availability><a:UnknownStatus>invented</a:UnknownStatus></a:availability><a:extension><other xmlns="urn:invented"/></a:extension><a:routeFormed x:href="urn:uuid:11111111-1111-4111-8111-111111111111"/>'))
        self.assertEqual(len(d['routes']),1);self.assertEqual(d['stats']['ignored_route_parts'],3);self.assertTrue(d['routes'][0]['requiresReview']);self.assertNotIn('available',d['routes'][0])
    def test_unknown_field_still_rejects_only_its_owner(self):
        d=self.read(route()+route(1,extra='<a:unknown/>'));self.assertEqual(len(d['routes']),1);self.assertEqual(d['rejected'][0]['reason'],'unsupported-field')
    def test_versions_51_and_511(self):
        for version in ('5.1','5.1.1'):
            self.assertEqual(len(R.read(document(route(),version=version))['routes']),1)
    def test_twenty_four_hour_and_invalid_seconds_reject_only_owner(self):
        for stamp in ('2030-01-03T24:00:00','2030-01-03T23:59:60Z','2030-01-03T25:00:00'):
            d=self.read(route()+route(1,stamp=stamp));self.assertEqual(len(d['routes']),1);self.assertEqual(d['rejected'][0]['reason'],'bad-snapshot')
        self.assertEqual(len(self.read(route(stamp='2030-01-03T23:59:59'))['routes']),1)
    def test_route_without_zone_and_point_with_zone_are_independent(self):
        d=self.read(route()+point());self.assertIsNone(d['snapshot']);self.assertIsNone(d['routes'][0]['snapshot']['timezone']);self.assertEqual(d['points'][0]['snapshot']['timezone'],'Z')
    def test_distinct_snapshot_dates_remain_on_their_owners(self):
        d=self.read(route()+route(1,stamp='2030-01-04T00:00:00'));self.assertEqual(len(d['routes']),2);self.assertIsNone(d['snapshot'])
    def test_five_distinct_identifiers_do_not_abort_neighbour(self):
        extra=''.join('<g:identifier codeSpace="urn:uuid:">55555555-5555-4555-8555-%012d</g:identifier>'%i for i in range(4))
        d=self.read(route()+route(1).replace('<a:timeSlice>',extra+'<a:timeSlice>',1));self.assertEqual(len(d['routes']),1);self.assertEqual(d['rejected'][0]['reason'],'resource-limit');self.assertEqual(len(d['rejected'][0]['uuidCandidates']),4)
    def test_cumulative_note_limit_rejects_owner_without_losing_neighbours(self):
        with patch.object(R,'MAX_NOTES',1):
            d=self.read(route(extra=note())+route(1,extra=note())+route(2));self.assertEqual(len(d['routes']),2);self.assertEqual(d['rejected'][0]['reason'],'resource-limit')
    def test_cumulative_translation_limit_is_owner_local(self):
        with patch.object(R,'MAX_TRANSLATIONS',1):
            d=self.read(route(extra=note())+route(1,extra=note())+route(2));self.assertEqual(len(d['routes']),2);self.assertEqual(len(d['rejected']),1)
    def test_upper_language_normalises_and_invalid_shapes_reject(self):
        self.assertEqual(self.read(route(extra=note(lang='ENG')))['routes'][0]['notes'][0]['texts'][0]['lang'],'eng')
        for lang in ('e'*40,'12a','e-n','en',''):
            d=self.read(route()+route(1,extra=note(lang=lang)));self.assertEqual(len(d['routes']),1);self.assertEqual(len(d['rejected']),1)
    def test_case_equivalent_language_declarations_agree(self):
        text=note(lang='ENG').replace('<a:LinguisticNote>','<a:LinguisticNote lang="eng">');self.assertEqual(self.read(route(extra=text))['routes'][0]['notes'][0]['texts'][0]['lang'],'eng')
    def test_accuracy_values_and_units_are_validated(self):
        for accuracy,unit in [('-5','M'),('NaN','M'),('12,5','M'),('100001','M'),('12.5',None),('12.5','UNKNOWN')]:
            d=self.read(route()+point(accuracy=accuracy,unit=unit));self.assertEqual(len(d['routes']),1);self.assertFalse(d['points']);self.assertEqual(d['rejected'][0]['reason'],'bad-values')
        for accuracy in ('0','12.5','100000'):
            self.assertEqual(len(self.read(point(accuracy=accuracy))['points']),1)
    def test_unread_positions_reject_only_point(self):
        for position in ('NaN 10','91 10','55 181','55','55,0 10'):
            d=self.read(route()+point().replace('55.0 10.0',position));self.assertEqual(len(d['routes']),1);self.assertFalse(d['points']);self.assertEqual(d['rejected'][0]['reason'],'bad-coordinate')
    def test_missing_position_rejects(self):
        d=self.read(route()+point().replace('<g:pos>55.0 10.0</g:pos>',''));self.assertEqual(len(d['routes']),1);self.assertEqual(d['rejected'][0]['reason'],'missing-position')
    def test_unknown_crs_and_axis_order_are_not_repaired(self):
        for attr in ('srsName="EPSG:3857"','srsName="EPSG:4326" axisLabels="Long Lat"'):
            d=self.read(point().replace('srsName="urn:ogc:def:crs:EPSG::4326"',attr));self.assertFalse(d['points']);self.assertEqual(d['rejected'][0]['reason'],'unsupported-crs')

if __name__=='__main__':unittest.main()
