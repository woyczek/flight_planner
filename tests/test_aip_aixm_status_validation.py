"""Invented closed schedule values and the non-availability presentation contract."""
import ast,json,sys,unittest
from pathlib import Path
sys.path[:0]=[str(Path(__file__).resolve().parents[1]/'tools'),str(Path(__file__).parent)]
import aip_aixm_navaid_status as R
from aixm_navaid_status_fixtures import document,feature,status,sheet,value

class Validation(unittest.TestCase):
    def read(self,body):return R.read(document(feature()+feature(1,extra=status(body=sheet(body)))))
    def test_bad_values_reject_owner_not_neighbour(self):
        for field,bad in [('timeReference','FOO'),('day','FOO'),('dayTil','MAYBE'),('startTime','99:99'),('endTime','24:01'),('startDate','2030-13-45'),('endDate','31-04'),('startEvent','FOO'),('endEvent','MAYBE'),('excluded','MAYBE'),('daylightSavingAdjust','MAYBE'),('startEventInterpretation','MAYBE')]:
            with self.subTest(field=field,bad=bad):
                d=self.read(value(field,bad));self.assertEqual(len(d['records']),1);self.assertEqual(d['rejected'][0]['reason'],'bad-values')
    def test_status_uses_navaid_code_list_not_generic_service_status(self):
        for code in ('FOO','MAYBE','NORMAL'):
            bad=status(body='').replace('OPERATIONAL',code);d=R.read(document(feature()+feature(1,extra=bad)));self.assertEqual(len(d['records']),1);self.assertEqual(d['rejected'][0]['reason'],'bad-values')
        for code in ('OPERATIONAL','ONTEST','UNSERVICEABLE','PARTIAL','OTHER'):
            self.assertEqual(len(R.read(document(feature(extra=status(body='').replace('OPERATIONAL',code))))['records']),1)
    def test_month_day_is_day_first_with_real_calendar_validation(self):
        for date in ('31-12','29-02','30-11','SDLST','EDLST'):
            self.assertEqual(len(self.read(value('startDate',date))['records']),2)
        for date in ('12-31','31-02','00-01','01-13'):
            self.assertEqual(len(self.read(value('startDate',date))['records']),1)
    def test_aixm_end_of_day_24_00_is_valid_not_a_snapshot_clock(self):
        for clock in ('00:00','23:59','24:00'):
            self.assertEqual(len(self.read(value('endTime',clock))['records']),2)
    def test_only_published_time_reference_codes(self):
        for code in ('UTC','UTC-12','UTC-1','UTC+1','UTC+14','OTHER'):
            self.assertEqual(len(self.read(value('timeReference',code))['records']),2)
        for code in ('UTC+15','UTC-13','LOCAL','UTC+05'):
            self.assertEqual(len(self.read(value('timeReference',code))['records']),1)
    def test_relative_time_needs_decimal_and_explicit_duration_unit(self):
        for text,unit in [('-15','MIN'),('12.5','SEC'),('+2','HR')]:
            self.assertEqual(len(self.read(value('startTimeRelativeEvent',text,unit))['records']),2)
        for text,unit in [('NaN','MIN'),('99:99','MIN'),('15',None),('1','FT')]:
            self.assertEqual(len(self.read(value('startTimeRelativeEvent',text,unit))['records']),1)
    def test_schedule_code_cannot_carry_numeric_unit(self):
        self.assertEqual(len(self.read(value('day','MON','M'))['records']),1)
    def test_output_is_published_status_not_current_availability(self):
        d=R.read(document(feature(extra=status())));record=d['records'][0];self.assertIn('publishedStatuses',record)
        forbidden={'availability','available','disponible','serviceable','currentAvailability','active'}
        def keys(v):
            if isinstance(v,dict):
                for key,value_ in v.items():yield key;yield from keys(value_)
            elif isinstance(v,list):
                for value_ in v:yield from keys(value_)
        self.assertFalse(forbidden.intersection(keys(d)))
    def test_no_private_component_reader_dependency(self):
        tree=ast.parse(Path(R.__file__).read_text(encoding='utf-8-sig'));imports=[n.module for n in ast.walk(tree) if isinstance(n,ast.ImportFrom)];self.assertNotIn('aip_aixm_navaid_components',imports);self.assertIn('aip_aixm_status_rules',imports)
    def test_screen_requires_its_own_status_presentation_proof(self):
        root=Path(__file__).resolve().parents[1]
        # No screen currently consumes this author component. A first consumer
        # must replace this guard with its real screen/label proof before entry.
        for folder in ('frame','modules','shared'):
            for path in (root/folder).rglob('*.js'):
                self.assertNotIn('publishedStatuses',path.read_text(encoding='utf-8-sig'),str(path))

if __name__=='__main__':unittest.main()
