"""A PDF fill flag on an open line does not create an area or erase its stroke."""
import copy,json,pathlib,sys,types,unittest
sys.path[:0]=[str(pathlib.Path(__file__).resolve().parents[1]/'tools/report-vfr'),str(pathlib.Path(__file__).parent)]
import vac_trace_geometry as T,vac_auto as V
from test_vac_trace_widths import native
from test_vac_complex_traces import read

class ZeroAreaFill(unittest.TestCase):
 def test_filled_flag_open_stroke_keeps_exact_commands_points_and_pattern(self):
  for width in (1.28,1.294,1.52):
   a=native(width);b=copy.deepcopy(a);b['fill']=True
   for dash in ([],[6,3]):
    a['dash']=b['dash']=(dash,0);x=read([a],styles='published');y=read([b],styles='published');self.assertEqual(x,y);self.assertEqual(y['fragments'][0]['commands'],a['path'])
 def test_automatic_capture_keeps_zero_area_stroke(self):
  o=native(1.294);o['fill']=True;page=types.SimpleNamespace(curves=[],lines=[o]);cal={'longitude':[0,30,300,30.1],'latitude':[0,23.1,300,23],'mapBoundsPdf':[0,0,300,300]};f=V.automatic_features(page,cal,'ZZZZ','VAC',1);self.assertEqual(len(f),1);self.assertEqual([x['pdfXY'] for x in f[0]['segments'][0]['vertices']],[[50,100],[100,100]])
 def test_fill_without_stroke_never_becomes_a_track(self):
  o=native(1.4);o.update(fill=True,stroke=False);self.assertEqual(read([o],styles='published')['fragments'],[])
 def test_filled_polygon_curve_closed_line_and_multiple_moves_are_not_tracks(self):
  for path in ([['m',[50,100]],['l',[100,100]],['l',[100,120]],['h']], [['m',[50,100]],['l',[100,100]],['h']], [['m',[50,100]],['c',[60,80],[80,80],[100,100]]], [['m',[50,100]],['m',[100,100]]]):
   o=native(1.4);o.update(fill=True,path=path);self.assertFalse(T.has_no_fill_area(o));self.assertEqual(read([o],styles='published')['fragments'],[])
 def test_bad_or_degenerate_points_do_not_qualify(self):
  for endpoint in ([50,100],(50,100),[float('nan'),100],[10001,100],[True,100]):
   o=native(1.4);o.update(fill=True,path=[['m',[50,100]],['l',endpoint]]);self.assertFalse(T.has_no_fill_area(o))
 def test_unknown_truthy_fill_flag_does_not_take_the_exception(self):
  for flag in ('yes',1,{'unexpected':True}):
   o=native(1.4);o['fill']=flag
   self.assertFalse(T.has_no_fill_area(o))
 def test_line_source_is_not_changed_and_deterministic(self):
  o=native(1.4);o['fill']=True;saved=copy.deepcopy(o);a=read([o],styles='published');b=read([o],styles='published');self.assertEqual(json.dumps(a,sort_keys=True),json.dumps(b,sort_keys=True));self.assertEqual(o,saved)
 def test_two_disconnected_filled_flag_lines_keep_their_gap(self):
  a=native(1.4);b=native(1.4);a['fill']=b['fill']=True;b.update(ref='L1',path=[['m',[110,100]],['l',[180,100]]]);r=read([a,b],styles='published');self.assertEqual(len(r['components']),2);self.assertEqual(r['fragments'][0]['pdfXY'][-1],[100,100]);self.assertEqual(r['fragments'][1]['pdfXY'][0],[110,100]);self.assertFalse(r['complete'])

if __name__=='__main__':unittest.main()
