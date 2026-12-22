"""Invented report-point column glue, arrow marks and source-word boundaries."""
import pathlib,sys,unittest
sys.path[:0]=[str(pathlib.Path(__file__).resolve().parents[1]/'tools/report-vfr')]
import vac_parser as V,vac_named_references as N
SHA='a'*64
class ReportPoints(unittest.TestCase):
 def test_arrow_and_altitude_column_do_not_become_part_of_code(self):
  for constraint in ('1100 MAX','1100','1000 MIN / 1600 MAX'):
   text='AD 3 ZZAA\nHEL specific reporting points\n24°12\'03.0"N - 030°11\'06.0"E067°/2.5 NM ZAB'+constraint+'H1←\n'
   self.assertEqual([p['code'] for p in V.extract_points([text],'ZZAA','VACH')],['H1'])
   r=N.read([text],sha256=SHA,kind='VACH');self.assertEqual([p['id'] for p in r['points']],['H1']);self.assertEqual(r['points'][0]['source']['page'],1)
 def test_other_arrow_marks_do_not_supply_direction(self):
  for mark in ('←','→','↑','↓','↔'):
   self.assertEqual(N.row_code('','067°/2.5 NM ZAB1100 MAXH1'+mark),'H1')
 def test_prefix_suffix_conflict_is_not_arbitrarily_resolved(self):
  self.assertIsNone(N.row_code('H1','H2'));self.assertEqual(N.row_code('H1','Pylone'),'H1')
 def test_unit_glue_and_known_nonidentifiers_keep_previous_meaning(self):
  self.assertEqual(N.row_code('NMNW','x'),'NW');self.assertIsNone(N.row_code('BMC','x'));self.assertEqual(N.row_code('','3.0 NMNW'),'NW')
 def test_double_prime_coordinates_and_impossible_values(self):
  text='AD 3 ZZAA\nSpecific points\nH1 24°12’03’’N - 030°11’06’’E\n'
  self.assertEqual(len(N.read([text],sha256=SHA,kind='VACH')['points']),1)
  self.assertEqual(V.extract_points([text.replace('24°','94°')],'ZZAA','VACH'),[])
 def test_no_heading_never_creates_point(self):
  self.assertEqual(V.extract_points(['H1 24°12\'03"N - 030°11\'06"E'],'ZZAA','VACH'),[])
if __name__=='__main__':unittest.main()
