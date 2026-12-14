"""Invented automatic source strokes must not acquire review-only joins."""
import pathlib,sys,types,unittest
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'tools/report-vfr'))
import vac_auto as V
class SourceGaps(unittest.TestCase):
 def test_interrupted_collinear_strokes_keep_their_source_gap(self):
  def line(a,b):return {'path':[['m',a],['l',b]],'pts':[a,b],'x0':min(a[0],b[0]),'x1':max(a[0],b[0]),'top':min(a[1],b[1]),'bottom':max(a[1],b[1]),'stroke':True,'fill':False,'linewidth':1.4,'stroking_color':[0,0,0],'dash':([],0)}
  p=types.SimpleNamespace(curves=[],lines=[line([50,100],[100,100]),line([110,100],[180,100])]);cal={'longitude':[0,30,300,30.1],'latitude':[0,23.1,300,23],'mapBoundsPdf':[0,0,300,300]};rows=V.automatic_features(p,cal,'ZZZZ','VAC',1);segments=[s for r in rows for s in r['segments']]
  self.assertEqual([s['id'] for s in segments],['L0:0','L1:0']);self.assertTrue(all(s.get('origin')!='cartographic_continuation' for s in segments));self.assertEqual(segments[0]['vertices'][-1]['pdfXY'],[100,100]);self.assertEqual(segments[1]['vertices'][0]['pdfXY'],[110,100])
if __name__=='__main__':unittest.main()
