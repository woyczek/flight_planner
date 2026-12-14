"""Invented native PDF: separate airplane and rotor source observations."""
import io,json,pathlib,sys,tempfile,unittest
from unittest.mock import patch
sys.path[:0]=[str(pathlib.Path(__file__).resolve().parents[1]/'tools/report-vfr'),str(pathlib.Path(__file__).parent)]
import vac_auto as A
from test_vac_aircraft_glyphs import plane,rotor
from test_vac_pictogram_paths import stroke

def original():
 from pypdf import PdfWriter
 from pypdf.generic import DictionaryObject,NameObject,DecodedStreamObject
 h=400;ops=[]
 def text(s,x,y):
  escaped=s.replace('\\',r'\\').replace('(',r'\(').replace(')',r'\)');ops.append(f'BT /F1 7 Tf 1 0 0 1 {x} {h-y} Tm ({escaped}) Tj ET')
 text('VISUAL LANDING',10,350);text('LAT: 23 00 00 N LONG: 030 00 00 E',10,365);text('AIRAC 2026-11-26',10,380)
 # Two published controls per axis; whole map frame encloses the symbols.
 for x,label in [(80,"030°00'"),(280,"030°02'")]:
  ops.append(f'0 .5 .8 RG .3 w {x} 400 m {x} 388 l S');text(label,x-13.5,6)
 for y,label in [(20,"23°02'"),(200,"23°00'")]:
  ops.append(f'0 .5 .8 RG .3 w 0 {h-y} m 12 {h-y} l S');text(label,0,y)
 # Right/lower boundary ticks are source map bounds, not manufactured geometry.
 ops.extend(['0 .5 .8 RG .3 w 300 380 m 312 380 l S','0 .5 .8 RG .3 w 280 100 m 280 88 l S'])
 for s,y in [('360°',56),('180°',5),('36',54),('18',7)]:text(s,150,y)
 objects=plane()+rotor()+[stroke('L0',[[80,100],[98,100]],'black'),stroke('L1',[[122,100],[150,100],[150,50]],'black'),stroke('L2',[[240,100],[222,100]],'green'),stroke('L3',[[192,100],[150,100],[150,50]],'green'),dict(stroke('L99',[[150,48],[150,10]],'black'),linewidth=3)]
 for o in objects:
  sc=o['stroking_color'];fc=o.get('non_stroking_color',[0,0,0]);ops.append(' '.join(map(str,sc))+' RG '+' '.join(map(str,fc))+' rg '+str(o['linewidth'])+' w')
  for c in o['path']:ops.append(' '.join(str(v) for p in c[1:] for v in (p[0],h-p[1]))+' '+c[0])
  ops.append('B' if o['fill'] else 'S')
 writer=PdfWriter();page=writer.add_blank_page(500,h);font=DictionaryObject({NameObject('/Type'):NameObject('/Font'),NameObject('/Subtype'):NameObject('/Type1'),NameObject('/BaseFont'):NameObject('/Helvetica'),NameObject('/Encoding'):NameObject('/WinAnsiEncoding')});page[NameObject('/Resources')]=DictionaryObject({NameObject('/Font'):DictionaryObject({NameObject('/F1'):writer._add_object(font)})});stream=DecodedStreamObject();stream.set_data('\n'.join(ops).encode('cp1252'));page[NameObject('/Contents')]=writer._add_object(stream);out=io.BytesIO();writer.write(out);return out.getvalue()

class AutomaticPictograms(unittest.TestCase):
 def test_both_automatic_apis_keep_typed_hands_and_original_gap(self):
  with tempfile.TemporaryDirectory() as name:
   p=pathlib.Path(name)/'invented.pdf';p.write_bytes(original());entry={'icao':'ZZZZ','sources':{'VAC':{'file':str(p)}}};seed=A.automatic_seed(entry);out=A.extract_automatic(entry)
   self.assertEqual(out['vac']['pictogramCircuitObservations'],seed['vac']['pictogramCircuitObservations']);page=out['vac']['pictogramCircuitObservations']['VAC'][0]
   self.assertEqual({(x['runway'],x['aircraftKind'],x['hand']) for x in page['observations']},{('36','fixed-wing','MG'),('36','rotorcraft','MD')},page)
   self.assertEqual(page['sha256'],A.circuit_source_sha(p));self.assertEqual(page['page'],1);self.assertEqual(out['vac']['circuits'],[]);self.assertEqual(out['vac']['circuitReading'],A.CIRCUIT_READING)
   self.assertTrue(all(not x['occlusion']['geometryAdded'] for x in page['observations']));before=json.dumps(out,sort_keys=True,ensure_ascii=False)
   (pathlib.Path(name)/'sia/base').mkdir(parents=True);(pathlib.Path(name)/'sia/base/aerodromes.json').write_text('broken base');(pathlib.Path(name)/'previous.json').write_text('broken previous')
   self.assertEqual(json.dumps(A.extract_automatic(entry),sort_keys=True,ensure_ascii=False),before)
 def test_unscoped_source_never_supplies_a_hand(self):
  with tempfile.TemporaryDirectory() as name:
   p=pathlib.Path(name)/'invented.pdf';p.write_bytes(original());entry={'icao':'ZZZZ','sources':{'VAC':{'file':str(p)}}};out=A.extract_automatic(entry);self.assertTrue(out['vac']['pictogramCircuitObservations']['VAC'][0]['observations'])
   # No calibration means no scope proof and no source-directed hand.
   with patch.object(A,'automatic_calibration',return_value=None):empty=A.extract_automatic(entry)
   self.assertEqual(empty['vac']['pictogramCircuitObservations']['VAC'][0]['observations'],[])

 def test_combined_source_output_at_bound_and_one_less_is_closed(self):
  with tempfile.TemporaryDirectory() as name:
   p=pathlib.Path(name)/'invented.pdf';p.write_bytes(original());entry={'icao':'ZZZZ','sources':{'VAC':{'file':str(p)}}};out=A.extract_automatic(entry);v=out['vac'];reports=[v['aircraftGlyphCandidates']['VAC'][0],v['greenTrackCandidates']['VAC'][0],v['pictogramCircuitObservations']['VAC'][0]];n=len(json.dumps(reports,ensure_ascii=False,allow_nan=False,separators=(',',':')))
   with patch.object(A,'MAX_PICTOGRAM_SOURCE_CHARS',n):self.assertEqual(A.extract_automatic(entry),out)
   with patch.object(A,'MAX_PICTOGRAM_SOURCE_CHARS',n-1):bad=A.extract_automatic(entry)
   self.assertEqual(bad['vac']['pictogramCircuitObservations']['VAC'][0]['observations'],[]);self.assertIn('bound',bad['vac']['pictogramCircuitObservations']['VAC'][0]['detail']);self.assertEqual(bad['vac']['nativeTrackCandidates'],v['nativeTrackCandidates'])

if __name__=='__main__':unittest.main()
