"""Invented final-turn diagram pages, all source positions and bounds included."""
import copy,hashlib,json,pathlib,sys,tempfile,unittest
from unittest.mock import patch
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'tools/report-vfr'))
import vac_auto as A
P=pathlib.Path(__file__).parent/'fixtures/vac_final_turns/forked-final.json'
def fixture():return json.loads(P.read_text(encoding='utf-8'))
def read(v):return A.circuit_rows(v['objects'],v['labels'],v['text'],'ZZZZ','VAC',1,'0'*64)
def cluster(v,dx,dy,index,runway):
 v=copy.deepcopy(v)
 for o in v['objects']:
  o['ref']=o['ref'][0]+str(index*10+int(o['ref'][1:]))
  for c in o['path']:
   for p in c[1:]:p[0]+=dx;p[1]+=dy
 for r in v['labels']:r['x']+=dx;r['y']+=dy
 v['labels'][0]['text']=f'{runway:02}';v['labels'][1]['text']=f'{runway*10:03}°'
 return v

def invented_pdf(v):
 height=v['size'][1];commands=['BT /F1 10 Tf 1 0 0 1 20 270 Tm (VISUAL LANDING) Tj ET']
 for index,line in enumerate(v.get('extraLines',[])):
  escaped=line.replace('\\',r'\\').replace('(',r'\(').replace(')',r'\)');commands.append(f'BT /F1 7 Tf 1 0 0 1 20 {250-index*12} Tm ({escaped}) Tj ET')
 for r in v['labels']:
  text=r['text'].replace('°',r'\260');commands.append(f"BT /F1 7 Tf 1 0 0 1 {r['x']} {height-r['y']} Tm ({text}) Tj ET")
 for o in v['objects']:
  commands.append('0 G 0 g '+str(o['linewidth'])+' w')
  for c in o['path']:
   args=' '.join(str(x) for p in c[1:] for x in (p[0],height-p[1]));commands.append(args+' '+c[0])
  commands.append('f' if o['fill'] else 'S')
 stream='\n'.join(commands).encode('ascii');objs=[b'<< /Type /Catalog /Pages 2 0 R >>',b'<< /Type /Pages /Kids [3 0 R] /Count 1 >>',b'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 360 300] /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>',b'<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>',b'<< /Length '+str(len(stream)).encode()+b' >>\nstream\n'+stream+b'\nendstream'];body=bytearray(b'%PDF-1.4\n');offsets=[0]
 for i,o in enumerate(objs,1):offsets.append(len(body));body.extend(f'{i} 0 obj\n'.encode()+o+b'\nendobj\n')
 xref=len(body);body.extend(b'xref\n0 6\n0000000000 65535 f \n')
 for n in offsets[1:]:body.extend(f'{n:010} 00000 n \n'.encode())
 body.extend(f'trailer\n<< /Size 6 /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n'.encode());return bytes(body)

class Circuits(unittest.TestCase):
 def test_positioned_fork_reads_both_published_hands_with_exact_source(self):
  r=read(fixture());self.assertEqual(set(r),{'circuits','unread','stats'});self.assertEqual(set(r['stats']),{'objects','commands','samples','checks','arrows','circuits'});self.assertEqual({(c['runway'],c['hand']) for c in r['circuits']},{('13','MG'),('13','MD')});self.assertEqual(r['stats']['circuits'],2)
  for c in r['circuits']:
   self.assertEqual(set(c),{'id','runway','hand','altitudeFt','heightFt','altitudeReference','heightReference','chartKind','page','sha256','handMethod','status','requiresReview','unread','source'});self.assertEqual(c['source']['arrowTipPdfXY'],[110,100]);self.assertEqual(c['source']['runwayPdfXY'],[121,98]);self.assertEqual(c['sha256'],'0'*64);self.assertEqual(c['page'],1);self.assertTrue(c['requiresReview']);self.assertIsNone(c['altitudeFt']);self.assertIn('circuit-geometry-unread',c['unread']);self.assertNotIn('geometry',c)
 def test_single_branch_and_mirror_have_opposite_hands(self):
  v=fixture();v['objects'].pop();self.assertEqual([x['hand'] for x in read(v)['circuits']],['MG'])
  for o in v['objects']:
   for c in o['path']:
    for p in c[1:]:p[1]=200-p[1]
  for r in v['labels']:r['y']=200-r['y']
  self.assertEqual([x['hand'] for x in read(v)['circuits']],['MD'])
 def test_source_paint_order_and_path_direction_do_not_set_flight_direction(self):
  v=fixture()
  for o in v['objects'][2:]:
   p=o['path'];o['path']=[['m',p[1][3]],['c',p[1][2],p[1][1],p[0][1]]]
  a=v['objects'][0];p=[c[1] for c in a['path'][:-1]];a['path']=[['m',p[1]],['l',p[2]],['l',p[3]],['l',p[0]],['h']];v['objects'].reverse()
  self.assertEqual({x['hand'] for x in read(v)['circuits']},{'MG','MD'})
 def test_missing_arrow_or_shaft_does_not_invent_direction(self):
  for ref in ('C0','L0'):
   v=fixture();v['objects']=[o for o in v['objects'] if o['ref']!=ref];self.assertEqual(read(v)['circuits'],[])
 def test_unmatched_or_ambiguous_runway_labels_are_unread(self):
  for label in ('320°','130'):
   v=fixture();v['labels'][1]['text']=label;self.assertEqual(read(v)['circuits'],[])
  v=fixture();v['labels'].append(copy.deepcopy(v['labels'][1]));self.assertEqual(read(v)['circuits'],[])
 def test_unknown_ink_and_dashed_finals_are_not_the_measured_family(self):
  v=fixture()
  for o in v['objects'][1:]:o['stroking_color']=[0,0,1]
  self.assertEqual(read(v)['circuits'],[])
  v=fixture();v['objects'][1]['dash']=([3,3],0);self.assertEqual(read(v)['circuits'],[])
 def test_object_label_and_command_counts_pass_exact_limit_and_refuse_next(self):
  for key,constant,item in [('objects','MAX_CIRCUIT_OBJECTS',{}),('labels','MAX_CIRCUIT_LABELS',{'text':'','x':0,'y':0})]:
   v={'text':'VISUAL LANDING','objects':[],'labels':[]};v[key]=[copy.deepcopy(item) for _ in range(getattr(A,constant))];self.assertEqual(read(v)['circuits'],[]);v[key].append(copy.deepcopy(item))
   with self.assertRaises(ValueError):read(v)
  v={'text':'VISUAL LANDING','labels':[],'objects':[{'path':[['h']]*A.MAX_CIRCUIT_COMMANDS}]};self.assertEqual(read(v)['stats']['commands'],A.MAX_CIRCUIT_COMMANDS);v['objects'][0]['path'].append(['h'])
  with self.assertRaises(ValueError):read(v)
 def test_sample_count_is_cumulative_per_page_at_the_actual_bound(self):
  v={'text':'VISUAL LANDING','labels':[],'objects':[{'ref':'L'+str(i),'path':[['m',[0,0]],['l',[1,0]]],'stroke':True,'fill':False,'linewidth':1.4,'stroking_color':[0]} for i in range(A.MAX_CIRCUIT_SAMPLES//2)]};self.assertEqual(read(v)['stats']['samples'],A.MAX_CIRCUIT_SAMPLES);v['objects'].append({**v['objects'][0],'ref':'L99999'})
  with self.assertRaisesRegex(ValueError,'sample'):read(v)
 def bound_page(self,n):
  v={'text':'VISUAL LANDING','objects':[],'labels':[]}
  for i in range(n):
   c=cluster(fixture(),300*(i%4),220*(i//4),i,i+1);v['objects'].extend(c['objects']);v['labels'].extend(c['labels'])
  return v
 def test_output_count_at_32_and_one_beyond(self):
  self.assertEqual(len(read(self.bound_page(16))['circuits']),32)
  with self.assertRaisesRegex(ValueError,'output'):read(self.bound_page(17))
 def test_matching_budget_at_20000_and_next_comparison(self):
  v=self.bound_page(16);before=read(v)['stats']['checks'];remaining=A.MAX_CIRCUIT_CHECKS-before;self.assertEqual(remaining%16,0);v['labels'].extend({'text':'01','x':-9000,'y':-9000} for _ in range(remaining//16));self.assertEqual(read(v)['stats']['checks'],A.MAX_CIRCUIT_CHECKS);v['labels'].append({'text':'01','x':-9000,'y':-9000})
  with self.assertRaisesRegex(ValueError,'matching'):read(v)
 def test_automatic_seed_and_output_read_invented_pdf_without_calage_or_manual_selection(self):
  with tempfile.TemporaryDirectory() as root:
   p=pathlib.Path(root)/'invented.pdf';body=invented_pdf(fixture());p.write_bytes(body);entry={'icao':'ZZZZ','sources':{'VAC':{'file':str(p),'name':p.name,'sha256':hashlib.sha256(body).hexdigest()}}};audit=A.automatic_seed(entry);self.assertIsNone(audit['sources']['VAC']['pages'][0]['calibration']);self.assertEqual(len(audit['sources']['VAC']['circuits']),2);self.assertEqual(len(audit['vac']['circuits']),2);out=A.extract_automatic(entry);self.assertEqual({(c['runway'],c['hand']) for c in out['vac']['circuits']},{('13','MG'),('13','MD')});self.assertTrue(all(c['page']==1 and c['sha256']==entry['sources']['VAC']['sha256'] for c in out['vac']['circuits']));self.assertEqual(out['vac']['circuitReading'],A.CIRCUIT_READING)
 def test_pre_fix_automatic_cache_is_rebuilt_then_reused(self):
  import vac_parser as V,contextlib,io
  with tempfile.TemporaryDirectory() as root:
   root=pathlib.Path(root);p=root/'invented.pdf';body=invented_pdf(fixture());p.write_bytes(body);entry={'icao':'ZZZZ','sources':{'VAC':{'file':str(p),'name':p.name,'sha256':hashlib.sha256(body).hexdigest()}}};output=root/'output';seeds=root/'seeds.json';V.write(seeds,{'aerodromes':{}})
   old=A.extract_automatic(entry);old['vac'].pop('circuitReading');old['vac'].update({'parserVersion':V.VERSION,'circuits':[]});V.write(output/'base/ZZZZ.json',old)
   with patch.object(V,'inventory',return_value={'ZZZZ':copy.deepcopy(entry)}),patch.object(A,'extract_automatic',wraps=A.extract_automatic) as parser,contextlib.redirect_stdout(io.StringIO()):
    V.build(root,output,root/'legacy',['ZZZZ'],seeds_file=seeds);self.assertEqual(parser.call_count,1)
    self.assertEqual(len(V.read(output/'base/ZZZZ.json')['vac']['circuits']),2)
    V.build(root,output,root/'legacy',['ZZZZ'],seeds_file=seeds);self.assertEqual(parser.call_count,1)
 def test_reviewed_cache_does_not_require_the_automatic_epoch(self):
  import vac_parser as V,contextlib,io
  with tempfile.TemporaryDirectory() as root:
   root=pathlib.Path(root);p=root/'invented.pdf';body=invented_pdf(fixture());p.write_bytes(body);entry={'icao':'ZZZZ','sources':{'VAC':{'file':str(p),'name':p.name,'sha256':hashlib.sha256(body).hexdigest()}}};output=root/'output';seeds=root/'seeds.json';V.write(seeds,{'aerodromes':{'ZZZZ':{'name':'Invented field','VAC':{}}}})
   reviewed=V.extract_one(entry,V.read(seeds),root/'legacy');reviewed['vac'].pop('circuitReading',None);reviewed['vac'].update({'parserVersion':V.VERSION,'extractionMode':'reviewed_selection','reviewSha256':V.sha(seeds),'cacheKey':V.reader_cache_key(entry,'vac_parser.reviewed',V.VERSION,{'selection':V.read(seeds)['aerodromes']['ZZZZ']})});V.write(output/'base/ZZZZ.json',reviewed)
   with patch.object(V,'inventory',return_value={'ZZZZ':copy.deepcopy(entry)}),patch.object(V,'extract_one',side_effect=AssertionError('reviewed cache must be retained')),contextlib.redirect_stdout(io.StringIO()):
    result=V.build(root,output,root/'legacy',['ZZZZ'],seeds_file=seeds)
   self.assertEqual(result['errors'],[]);self.assertEqual(V.read(output/'base/ZZZZ.json'),reviewed)
 def test_other_titles_and_convex_arrowheads_stay_unread(self):
  v=fixture();v['text']='INVENTED APPROACH';self.assertEqual(read(v)['circuits'],[])
  v=fixture();v['objects'][0]['path']=[['m',[110,100]],['l',[100,95]],['l',[100,105]],['h']];self.assertEqual(read(v)['circuits'],[])
 def test_page_budget_refusal_never_returns_a_partial_circuit_set(self):
  with tempfile.TemporaryDirectory() as root:
   p=pathlib.Path(root)/'invented.pdf';body=invented_pdf(fixture());p.write_bytes(body);entry={'icao':'ZZZZ','sources':{'VAC':{'file':str(p),'name':p.name,'sha256':hashlib.sha256(body).hexdigest()}}};before=A.automatic_seed(entry)
   with patch.object(A,'MAX_CIRCUIT_ROWS',1):
    audit=A.automatic_seed(entry);out=A.extract_automatic(entry)
   self.assertEqual(audit['vac']['circuits'],[]);self.assertEqual(out['vac']['circuits'],[]);page=audit['sources']['VAC']['pages'][0];self.assertEqual(page['circuitUnread'],['circuit page output bound']);self.assertEqual(page['text'],before['sources']['VAC']['pages'][0]['text']);self.assertEqual(page['calibration'],before['sources']['VAC']['pages'][0]['calibration']);self.assertTrue(out['vac']['quality']['circuitUnread'])
 def test_source_byte_bound_and_original_hash_mismatch(self):
  with tempfile.TemporaryDirectory() as root:
   p=pathlib.Path(root)/'invented.pdf';block=b'x'*65536;h=hashlib.sha256()
   with p.open('wb') as f:
    for _ in range(512):f.write(block);h.update(block)
   self.assertEqual(A.circuit_source_sha(p),h.hexdigest())
   with p.open('ab') as f:f.write(b'x')
   with self.assertRaisesRegex(ValueError,'byte'):A.circuit_source_sha(p)
   p.write_bytes(invented_pdf(fixture()))
   with self.assertRaisesRegex(ValueError,'digest'):A.automatic_seed({'icao':'ZZZZ','sources':{'VAC':{'file':str(p),'sha256':'0'*64}}})

if __name__=='__main__':unittest.main()
