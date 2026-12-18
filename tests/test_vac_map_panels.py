"""Invented two-map PDF: each source frame has its own read grid."""
import copy,io,json,pathlib,sys,tempfile,types,unittest
from unittest.mock import patch
sys.path[:0]=[str(pathlib.Path(__file__).resolve().parents[1]/'tools/report-vfr'),str(pathlib.Path(__file__).parent)]
import vac_auto as A,vac_source_frames as F
SHA='f'*64

def scene(count=2):
 rects=[];lines=[];records=[]
 for i in range(count):
  x=20+220*i;rects.append({'x0':x,'top':80,'x1':x+180,'bottom':260,'width':180,'height':180,'stroke':True,'fill':False,'path':[]})
  for n in (50,130):
   for a,b in [([x+n,80],[x+n,90]),([x+n,250],[x+n,260]),([x,80+n],[x+10,80+n]),([x+170,80+n],[x+180,80+n])]:
    lines.append({'x0':min(a[0],b[0]),'x1':max(a[0],b[0]),'top':min(a[1],b[1]),'bottom':max(a[1],b[1]),'width':abs(a[0]-b[0]),'height':abs(a[1]-b[1]),'stroke':True,'fill':False,'stroking_color':[0,.5,.9],'path':[['m',a],['l',b]]})
  for text,px,py in [("012° 00'",x+37,87),("012° "+('10' if i==0 else '20')+"'",x+117,87),("52° "+('10' if i==0 else '20')+"'",x+5,130),("52° 00'",x+5,210)]:records.append({'text':text,'x':px,'y':py,'upright':True,'size':7})
 return types.SimpleNamespace(rects=rects,curves=[],lines=lines,width=220*count,height=360),records

def plan(count=2):
 p,r=scene(count);return F.calibrate_panels(p,r,[12.08,52.08],sha256=SHA,number=1)

def pdf_two_maps():
 page,records=scene();height=360;commands=['BT /F1 8 Tf 1 0 0 1 20 335 Tm (VISUAL LANDING) Tj ET','BT /F1 7 Tf 1 0 0 1 20 323 Tm (LAT: 52 05 00 N LONG: 012 05 00 E) Tj ET']
 for rect in page.rects:commands.append(f"0 G .5 w {rect['x0']} {height-rect['bottom']} 180 180 re S")
 for o in page.lines:commands.append(f"0 .5 .9 RG .5 w {o['path'][0][1][0]} {height-o['path'][0][1][1]} m {o['path'][1][1][0]} {height-o['path'][1][1][1]} l S")
 for rec in records:
  text=rec['text'].replace('°',chr(92)+'260');commands.append(f"0 .5 .9 rg BT /F1 7 Tf 1 0 0 1 {rec['x']} {height-rec['y']} Tm ({text}) Tj ET")
 for x in (60,280):commands.append(f'0 G 1.4 w {x} 190 m {x+90} 190 l S')
 stream='\n'.join(commands).encode('ascii');objects=[b'<< /Type /Catalog /Pages 2 0 R >>',b'<< /Type /Pages /Kids [3 0 R] /Count 1 >>',b'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 440 360] /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>',b'<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>',b'<< /Length '+str(len(stream)).encode()+b' >>\nstream\n'+stream+b'\nendstream'];body=bytearray(b'%PDF-1.4\n');offsets=[0]
 for n,obj in enumerate(objects,1):offsets.append(len(body));body.extend(f'{n} 0 obj\n'.encode()+obj+b'\nendobj\n')
 xref=len(body);body.extend(b'xref\n0 6\n0000000000 65535 f \n')
 for offset in offsets[1:]:body.extend(f'{offset:010} 00000 n \n'.encode())
 body.extend(f'trailer\n<< /Size 6 /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n'.encode());return bytes(body)

class MapPanels(unittest.TestCase):
 def test_two_independent_grids_have_different_coefficients(self):
  r=plan();self.assertEqual(len(r['maps']),2);a,b=r['maps'];self.assertNotEqual(a['calibration']['longitude'],b['calibration']['longitude']);self.assertAlmostEqual(a['calibration']['longitude'][3]-a['calibration']['longitude'][1],1/6);self.assertAlmostEqual(b['calibration']['longitude'][3]-b['calibration']['longitude'][1],1/3)
 def test_missing_second_axis_never_copies_first_calage(self):
  p,r=scene();r=[x for x in r if x['x']<240 or x['text'].startswith('012')];out=F.calibrate_panels(p,r,[12.08,52.08],sha256=SHA,number=1);self.assertIsNotNone(out['maps'][0]['calibration']);self.assertIsNone(out['maps'][1]['calibration']);self.assertEqual(out['maps'][1]['reason'],'panel-grid-unread')
 def test_no_reference_hemisphere_means_no_calage_on_either_map(self):
  p,r=scene();out=F.calibrate_panels(p,r,None,sha256=SHA,number=1);self.assertTrue(all(m['calibration'] is None for m in out['maps']))
 def test_native_scope_never_assigns_a_crossing_line_to_a_neighbour(self):
  maps=plan()['maps'];objects=[{'ref':'L0','x0':60,'x1':150,'top':170,'bottom':170,'stroke':True,'linewidth':1.4},{'ref':'L1','x0':280,'x1':370,'top':170,'bottom':170,'stroke':True,'linewidth':1.4},{'ref':'L2','x0':150,'x1':280,'top':170,'bottom':170,'stroke':True,'linewidth':1.4}];out,scope=F.scope_native(objects,maps);self.assertEqual([o['ref'] for o in out[maps[0]['id']]],['L0']);self.assertEqual([o['ref'] for o in out[maps[1]['id']]],['L1']);self.assertEqual(scope['unread'][0]['objectRef'],'L2')
 def test_exact_eight_maps_then_next_is_refused(self):
  self.assertEqual(len(plan(8)['maps']),8)
  with self.assertRaises(ValueError):plan(9)
 def test_work_and_output_exact_then_over(self):
  r=plan();size=len(json.dumps(r,ensure_ascii=False,allow_nan=False,separators=(',',':')))
  for k,n in [('MAX_PANEL_WORK',r['stats']['checks']),('MAX_PANEL_OUTPUT',size)]:
   with patch.object(F,k,n):self.assertEqual(plan(),r)
   with patch.object(F,k,n-1),self.assertRaises(ValueError):plan()
 def test_foreign_source_identity_and_excess_records_refuse(self):
  p,r=scene()
  with self.assertRaises(ValueError):F.calibrate_panels(p,r,[12,52],sha256='unknown',number=1)
  with self.assertRaises(ValueError):F.calibrate_panels(p,r*(F.MAX_PANEL_RECORDS//len(r)+1),[12,52],sha256=SHA,number=1)
 def test_full_source_pdf_projects_each_trace_with_its_own_grid(self):
  with tempfile.TemporaryDirectory() as name:
   p=pathlib.Path(name)/'invented.pdf';p.write_bytes(pdf_two_maps());a=A.extract_automatic({'icao':'ZZZZ','sources':{'VAC':{'file':str(p)}}});page=a['vac']['charts']['VAC']['pages'][0]
   self.assertIsNone(page['calibration']);self.assertEqual(len(page['calibrations']),2);self.assertEqual(len(page['features']),2);self.assertEqual(len({f['id'] for f in page['features']}),2);self.assertEqual(len({t['id'] for t in page['traceModel']['traces']}),2)
   spans=[]
   for f in page['features']:
    vs=f['segments'][0]['vertices'];spans.append(abs(vs[-1]['coordinates'][0]-vs[0]['coordinates'][0]));self.assertEqual(f['mapId'],f['calibrationId']);self.assertLessEqual(len(vs),15)
   self.assertAlmostEqual(max(spans)/min(spans),2)
 def test_repeat_and_disk_independence_on_complete_invented_pdf(self):
  with tempfile.TemporaryDirectory() as name:
   root=pathlib.Path(name);p=root/'invented.pdf';p.write_bytes(pdf_two_maps());entry={'icao':'ZZZZ','sources':{'VAC':{'file':str(p)}}};before=A.extract_automatic(entry);(root/'old-reader-result.json').write_text('{broken',encoding='utf-8');self.assertEqual(A.extract_automatic(entry),before)
 def test_reviewed_two_map_selection_has_own_transform_per_feature(self):
  from vac_reviewed import read as reviewed
  import vac_parser as P
  with tempfile.TemporaryDirectory() as name:
   p=pathlib.Path(name)/'invented.pdf';p.write_bytes(pdf_two_maps());sha=P.sha(p)
   left={'longitude':[70,12,150,12+1/6],'latitude':[130,52+1/6,210,52],'mapBoundsPdf':[20,80,200,260]};right={'longitude':[290,12,370,12+1/3],'latitude':[130,52+1/3,210,52],'mapBoundsPdf':[240,80,420,260]}
   entry={'icao':'ZZZZ','sources':{'VAC':{'file':str(p),'sha256':sha}}};seed={'sourceSha256':sha,'calibrations':{'1':left},'features':[{'key':'left','kind':'circuit','pdfPage':1,'vectorRefs':['L16'],'calibration':left},{'key':'right','kind':'circuit','pdfPage':1,'vectorRefs':['L17'],'calibration':right}]}
   out=reviewed(entry,{'aerodromes':{'ZZZZ':{'VAC':seed}}});page=out['vac']['charts']['VAC']['pages'][0];self.assertIsNone(page['calibration']);self.assertEqual(len(page['calibrations']),2);self.assertEqual(len(page['features']),2)
   spans=[]
   for f in page['features']:
    vs=f['segments'][0]['vertices'];spans.append(abs(vs[-1]['coordinates'][0]-vs[0]['coordinates'][0]));self.assertEqual(f['mapId'],f['calibrationId'])
   self.assertAlmostEqual(max(spans)/min(spans),2)
   one=copy.deepcopy(seed);one['features']=one['features'][1:];only=reviewed(entry,{'aerodromes':{'ZZZZ':{'VAC':one}}});self.assertEqual(len(only['vac']['charts']['VAC']['pages'][0]['features']),1)
   seed['features'][0]['vectorRefs']=['L17']
   with self.assertRaisesRegex(ValueError,'outside its own map'):reviewed(entry,{'aerodromes':{'ZZZZ':{'VAC':seed}}})
 def test_overlapping_panels_refuse_borrowed_grids(self):
  p,r=scene();p.rects[1]['x0']=100;p.rects[1]['x1']=280
  # Reproduce the first source grid shifted by 80 points: two actual,
  # geometrically overlapping frames cannot be merged to one page calage.
  p,r=scene();delta=-140
  for o in p.lines[8:]:
   o['x0']+=delta;o['x1']+=delta
   for c in o['path']:
    for xy in c[1:]:xy[0]+=delta
  p.rects[1]['x0']+=delta;p.rects[1]['x1']+=delta
  for rec in r[4:]:rec['x']+=delta
  out=F.calibrate_panels(p,r,[12.08,52.08],sha256=SHA,number=1);self.assertEqual(len(out['maps']),2);self.assertTrue(all(m['calibration'] is None for m in out['maps']));self.assertIn('overlapping-map-panels',out['unread'])

 def test_fitted_frame_outside_geographic_range_is_not_a_calage(self):
  p,r=scene()
  for rec in r:
   if rec['text'].startswith('012'):rec['text']=rec['text'].replace('012','999')
  out=F.calibrate_panels(p,r,[12,52],sha256=SHA,number=1);self.assertTrue(all(m['calibration'] is None for m in out['maps']));self.assertTrue(all(m['reason']=='panel-geographic-range' for m in out['maps']))

if __name__=='__main__':unittest.main()
