"""Invented long source turns, interior arrows and measured ink overlap."""
import copy,json,math,pathlib,sys,tempfile,unittest
from unittest.mock import patch
sys.path[:0]=[str(pathlib.Path(__file__).resolve().parents[1]/'tools/report-vfr'),str(pathlib.Path(__file__).parent)]
import vac_arrow_path_turns as P,vac_trace_geometry as T,vac_runway_axes as A,vac_auto as V
from test_vac_complex_traces import stroke
SHA='a'*64

def dart(ref,tip,u):
 n=[-u[1],u[0]];points=[[tip[k]+along*u[k]+side*n[k] for k in (0,1)] for along,side in [(0,0),(-10,-4),(-8,0),(-10,4)]]
 return {'ref':ref,'path':[['m',points[0]]]+[['l',p] for p in points[1:]]+[['h']],'fill':True,'stroke':False,'linewidth':.2,'non_stroking_color':[0]}
def source():
 objects=[stroke('C0',[['m',[160,180]],['l',[160,140]],['c',[160,110],[175,100],[201,100]]]),stroke('C1',[['m',[200,100]],['l',[240,100]],['c',[260,100],[270,110],[270,130]],['l',[270,180]]]),dart('C2',[160,150],[0,-1]),dart('C3',[270,145],[0,1])];strip=dict(stroke('L99',[['m',[270,190]],['l',[270,260]]]),linewidth=3);labels=[{'text':s,'x':270,'y':y} for s,y in [('180°',184),('000°',266),('18',182),('36',268)]];return objects,strip,labels

def reports(objects=None,strip=None,labels=None):
 o,s,l=source();o=o if objects is None else objects;s=s if strip is None else strip;l=l if labels is None else labels;t=T.read(o,l,'VISUAL LANDING',sha256=SHA,page=2,size=[500,500],kind='VAC',styles='published');axes=A.read([s],l,bounds=[0,0,500,500],sha256=SHA,page=2);return t,axes

def read(*args):return P.read(*reports(*args),icao='ZZZZ',kind='VAC')

def reverse(path):
 # Reverse invented native m/l/c commands exactly, not their sampled points.
 segments=[];last=path[0][1]
 for c in path[1:]:segments.append((last,c));last=c[-1]
 out=[['m',last]]
 for start,c in reversed(segments):out.append(['l',start] if c[0]=='l' else ['c',c[2],c[1],start])
 return out

def original():
 import io
 from pypdf import PdfWriter
 from pypdf.generic import DictionaryObject,NameObject,DecodedStreamObject
 h=400;ops=[]
 def text(s,x,y):
  escaped=s.replace('\\',r'\\').replace('(',r'\(').replace(')',r'\)');ops.append(f'BT /F1 7 Tf 1 0 0 1 {x} {h-y} Tm ({escaped}) Tj ET')
 text('VISUAL LANDING',10,350);text('LAT: 23 00 00 N LONG: 030 00 00 E',10,365);text('AIRAC 2026-11-26',10,380)
 for x,label in [(80,"030°00'"),(280,"030°04'")]:
  ops.append(f'0 .5 .8 RG .3 w {x} 400 m {x} 388 l S');text(label,x-13.5,6)
 for y,label in [(20,"23°04'"),(300,"23°00'")]:
  ops.append(f'0 .5 .8 RG .3 w 0 {h-y} m 12 {h-y} l S');text(label,0,y)
 ops.extend(['0 .5 .8 RG .3 w 300 380 m 312 380 l S','0 .5 .8 RG .3 w 280 100 m 280 88 l S'])
 objects,strip,labels=source()
 for label in labels:text(label['text'],label['x'],label['y'])
 for o in [*objects,strip]:
  ops.append('0 G 0 g '+str(o['linewidth'])+' w')
  for c in o['path']:ops.append(' '.join(str(v) for p in c[1:] for v in (p[0],h-p[1]))+' '+c[0])
  ops.append('f' if o['fill'] else 'S')
 writer=PdfWriter();page=writer.add_blank_page(500,h);font=DictionaryObject({NameObject('/Type'):NameObject('/Font'),NameObject('/Subtype'):NameObject('/Type1'),NameObject('/BaseFont'):NameObject('/Helvetica'),NameObject('/Encoding'):NameObject('/WinAnsiEncoding')});page[NameObject('/Resources')]=DictionaryObject({NameObject('/Font'):DictionaryObject({NameObject('/F1'):writer._add_object(font)})});stream=DecodedStreamObject();stream.set_data('\n'.join(ops).encode('cp1252'));page[NameObject('/Contents')]=writer._add_object(stream);body=io.BytesIO();writer.write(body);return body.getvalue()

class ArrowPathTurns(unittest.TestCase):
 def test_interior_arrows_orient_two_source_paths_without_a_connector(self):
  t,a=reports();saved=copy.deepcopy((t,a));r=P.read(t,a,icao='ZZZZ',kind='VAC');self.assertEqual((t,a),saved);self.assertEqual([(x['runway'],x['hand']) for x in r['rows']],[('18','MD')]);x=r['rows'][0];self.assertEqual(x['handMethod'],'published_arrow_path');self.assertEqual(len(x['source']['paths']),2);self.assertEqual(len(x['source']['overlaps']),1);self.assertEqual(x['source']['overlaps'][0]['stationPt'],1);self.assertEqual(x['source']['overlaps'][0]['residualPt'],0);self.assertFalse(x['source']['geometryAdded']);self.assertIn('complete-hand-coverage-unread',x['unread']);self.assertTrue(x['requiresReview'])
 def test_missing_final_arrow_or_unknown_runway_does_not_assign_a_hand(self):
  o,s,l=source();self.assertEqual(read([x for x in o if x['ref']!='C3'])['rows'],[]);self.assertEqual(read(o,s,[v for v in l if v['text'] not in ('18','36')])['rows'],[])
 def test_no_upstream_arrow_keeps_only_the_supported_final_path(self):
  o,s,l=source();r=read([x for x in o if x['ref']!='C2']);self.assertEqual(len(r['rows'][0]['source']['paths']),1);self.assertEqual(r['rows'][0]['source']['overlaps'],[])
 def test_overlap_tolerance_at_bound_and_next_point_never_bridges(self):
  for offset,count in [(.25,2),(.250001,1)]:
   o,s,l=source();o[0]['path'][-1][-1]=[201,100+offset];r=read(o,s,l);self.assertEqual(len(r['rows'][0]['source']['paths']),count)
  o,s,l=source();o[0]['path'][-1][-1]=[199.999,100];self.assertEqual(len(read(o,s,l)['rows'][0]['source']['paths']),1)
 def test_ambiguous_upstream_support_is_explicitly_unresolved(self):
  o,s,l=source();o.append(stroke('C8',[['m',[150,180]],['l',[150,140]],['c',[150,110],[175,100],[201,100]]]));o.append(dart('C9',[150,150],[0,-1]));r=read(o,s,l);self.assertEqual(r['rows'],[]);self.assertIn('ink-overlap-ambiguous',[x['reason'] for x in r['unresolved']])
 def test_reflection_and_native_paint_reversal_preserve_source_directions(self):
  o,s,l=source()
  for item in o[:2]:item['path']=reverse(item['path'])
  r=read(list(reversed(o)),s,l);self.assertEqual(r['rows'][0]['hand'],'MD');self.assertEqual(len(r['rows'][0]['source']['paths']),2);self.assertTrue(all(x['reverse'] for x in r['rows'][0]['source']['paths']))
  o,s,l=source()
  for item in [*o,s]:
   for c in item['path']:
    for p in c[1:]:p[0]=500-p[0]
  for v in l:v['x']=500-v['x']
  self.assertEqual(read(o,s,l)['rows'][0]['hand'],'MG')
 def test_exact_work_and_output_bounds_then_one_less(self):
  t,a=reports();r=P.read(t,a,icao='ZZZZ',kind='VAC');n=len(json.dumps(r,ensure_ascii=False,allow_nan=False,separators=(',',':')))
  with patch.object(P,'MAX_CHECKS',r['stats']['checks']),patch.object(P,'MAX_OUTPUT',n),patch.object(P,'MAX_ROWS',1):self.assertEqual(P.read(t,a,icao='ZZZZ',kind='VAC'),r)
  for key,val in [('MAX_CHECKS',r['stats']['checks']-1),('MAX_OUTPUT',n-1),('MAX_ROWS',0)]:
   with patch.object(P,key,val),self.assertRaises(ValueError):P.read(t,a,icao='ZZZZ',kind='VAC')
 def test_full_32_distinct_source_rows_and_the_33rd_refuses(self):
  # Structural ceiling proof with 32 separate source diagram figures; no
  # geographic north or operational runway layout is asserted by these axes.
  def batch(n):
   objects=[];axes=[]
   for i in range(n):
    dx,dy=300*(i%8),300*(i//8);o,strip,labels=source();path=copy.deepcopy(o[1]);arrow=copy.deepcopy(o[3]);path['ref']='C'+str(i);arrow['ref']='C'+str(100+i)
    for item in (path,arrow):
     for c in item['path']:
      for p in c[1:]:p[0]+=dx;p[1]+=dy
    objects.extend([path,arrow]);axes.append({'runways':[f'{i+1:02d}'],'diagramPdfXY':[[270+dx,190+dy],[270+dx,260+dy]],'widthPt':3})
   t=T.read(objects,[],'VISUAL LANDING',sha256=SHA,page=2,size=[3000,2000],kind='VAC',styles='published');return t,{'sha256':SHA,'page':2,'axes':axes}
  self.assertEqual(len(P.read(*batch(32),icao='ZZZZ',kind='VAC')['rows']),32)
  with self.assertRaises(ValueError):P.read(*batch(33),icao='ZZZZ',kind='VAC')
 def test_foreign_page_and_damaged_operands_refuse(self):
  for field,value in [('sha256','b'*64),('page',3)]:
   t,a=reports();a[field]=value
   with self.assertRaises(ValueError):P.read(t,a,icao='ZZZZ',kind='VAC')
  t,a=reports();t['fragments'][0]['commands'][1][1]=[float('nan'),2]
  with self.assertRaises(ValueError):P.read(t,a,icao='ZZZZ',kind='VAC')
 def test_no_io_no_previous_output_and_no_base_feedback(self):
  import builtins
  t,a=reports()
  with patch.object(builtins,'open',side_effect=AssertionError('unexpected IO')):self.assertEqual(P.read(t,a,icao='ZZZZ',kind='VAC'),P.read(t,a,icao='ZZZZ',kind='VAC'))

class AutomaticArrowPaths(unittest.TestCase):
 def test_full_source_pdf_both_apis_preserve_the_two_native_paths(self):
  with tempfile.TemporaryDirectory() as name:
   p=pathlib.Path(name)/'invented.pdf';p.write_bytes(original());entry={'icao':'ZZZZ','sources':{'VAC':{'file':str(p)}}};seed=V.automatic_seed(entry);out=V.extract_automatic(entry);self.assertEqual(out['vac']['arrowPathCircuitCandidates'],seed['vac']['arrowPathCircuitCandidates']);row=out['vac']['arrowPathCircuitCandidates']['VAC'][0]['rows'][0];self.assertEqual((row['runway'],row['hand']),('18','MD'));self.assertEqual(len(row['source']['paths']),2);self.assertFalse(row['source']['geometryAdded']);before=json.dumps(out,ensure_ascii=False,sort_keys=True)
   (pathlib.Path(name)/'sia/base').mkdir(parents=True);(pathlib.Path(name)/'sia/base/aerodromes.json').write_text('broken base');(pathlib.Path(name)/'previous-output.json').write_text('broken previous');self.assertEqual(json.dumps(V.extract_automatic(entry),ensure_ascii=False,sort_keys=True),before)
 def test_source_evidence_at_bound_and_one_less_is_a_closed_failure(self):
  with tempfile.TemporaryDirectory() as name:
   p=pathlib.Path(name)/'invented.pdf';p.write_bytes(original());entry={'icao':'ZZZZ','sources':{'VAC':{'file':str(p)}}};out=V.extract_automatic(entry);report=out['vac']['arrowPathCircuitCandidates']['VAC'][0];n=len(json.dumps(report,ensure_ascii=False,allow_nan=False,separators=(',',':')))
   with patch.object(V,'MAX_ARROW_PATH_SOURCE_CHARS',n):self.assertEqual(V.extract_automatic(entry),out)
   with patch.object(V,'MAX_ARROW_PATH_SOURCE_CHARS',n-1):bad=V.extract_automatic(entry)
   self.assertEqual(bad['vac']['arrowPathCircuitCandidates']['VAC'][0]['rows'],[]);self.assertIn('bound',bad['vac']['arrowPathCircuitCandidates']['VAC'][0]['detail']);self.assertEqual(bad['vac']['nativeTrackCandidates'],out['vac']['nativeTrackCandidates'])

if __name__=='__main__':unittest.main()
