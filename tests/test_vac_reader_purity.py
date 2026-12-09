"""Invented source PDFs: independence from previously generated products."""
import builtins,copy,json,pathlib,sys,tempfile,unittest
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'tools/report-vfr'))
from unittest.mock import patch
import vac_auto as A
import vac_parser as V
from test_vac_auto_circuits import fixture,invented_pdf

class ReviewedSourceOnly(unittest.TestCase):
 def test_previous_json_never_supplies_points_routes_or_notes(self):
  with tempfile.TemporaryDirectory() as root:
   root=pathlib.Path(root);p=root/'invented.pdf';p.write_bytes(invented_pdf(fixture()));digest=V.sha(p);entry={'icao':'ZZZZ','sources':{'VAC':{'file':str(p),'sha256':digest}}};seeds={'aerodromes':{'ZZZZ':{'VAC':{'sourceSha256':digest,'calibrations':{},'features':[]}}}};legacy=root/'legacy';legacy.mkdir();first=V.extract_one(entry,seeds,legacy);(legacy/'ZZZZ.json').write_text('{broken previous product',encoding='utf-8');second=V.extract_one(entry,seeds,legacy)
   first.pop('generatedAt');second.pop('generatedAt');self.assertEqual(first,second);self.assertEqual(second['points'],[])

def encoded(value):return json.dumps(value,ensure_ascii=False,allow_nan=False).encode('utf-8')

def source_setup(root):
 p=root/'source'/'invented.pdf';p.parent.mkdir();p.write_bytes(invented_pdf(fixture()));digest=V.sha(p);entry={'icao':'ZZZZ','sources':{'VAC':{'file':str(p),'sha256':digest}}};seeds={'aerodromes':{'ZZZZ':{'VAC':{'sourceSha256':digest,'calibrations':{},'features':[]}}}};return p,entry,seeds

class ByteIdenticalReadings(unittest.TestCase):
 def run_readers(self,root,entry,seeds):
  with patch.object(V,'stamp',side_effect=AssertionError('reader consulted the clock')):
   return [encoded(A.automatic_seed(entry)),encoded(A.extract_automatic(entry)),encoded(V.extract_one(entry,seeds,root/'data/sia/vfr'))]
 def test_two_replays_are_byte_identical(self):
  with tempfile.TemporaryDirectory() as name:
   root=pathlib.Path(name);p,entry,seeds=source_setup(root);self.assertEqual(self.run_readers(root,entry,seeds),self.run_readers(root,entry,seeds))
 def test_previous_product_present_or_absent_is_identical(self):
  with tempfile.TemporaryDirectory() as name:
   root=pathlib.Path(name);p,entry,seeds=source_setup(root);first=self.run_readers(root,entry,seeds)
   for folder in ('data/sia/vfr','data/sia/vac','data/sia/vac/base'):
    out=root/folder/'ZZZZ.json';out.parent.mkdir(parents=True,exist_ok=True);out.write_text('{"points":[{"id":"NEVER","lat":1,"lon":2}],"circuits":[{"hand":"MD"}]}',encoding='utf-8')
   self.assertEqual(first,self.run_readers(root,entry,seeds))
 def test_base_present_or_absent_is_identical_and_never_opened(self):
  with tempfile.TemporaryDirectory() as name:
   root=pathlib.Path(name);p,entry,seeds=source_setup(root);first=self.run_readers(root,entry,seeds)
   for filename in ('data/proc/2030-01-03/ZZZZ.json','data/sia/base/zz/2030-01-03/aerodromes.json','data/local/charts/ZZZZ.json'):
    path=root/filename;path.parent.mkdir(parents=True,exist_ok=True);path.write_text('{"runways":[{"id":"13","lat":12,"lon":34}]}',encoding='utf-8')
   seen=[];native_open=builtins.open;path_open=pathlib.Path.open
   def check(file):
    if isinstance(file,(str,pathlib.Path)):
     path=pathlib.Path(file).resolve();self.assertFalse(path.is_relative_to(root/'data'),str(path));seen.append(path)
   def opened(file,*args,**kwargs):check(file);return native_open(file,*args,**kwargs)
   def pathopened(file,*args,**kwargs):check(file);return path_open(file,*args,**kwargs)
   with patch('builtins.open',opened),patch.object(pathlib.Path,'open',pathopened):second=self.run_readers(root,entry,seeds)
   self.assertEqual(first,second);self.assertIn(p.resolve(),seen)

class SourceOrdering(unittest.TestCase):
 def test_dictionary_order_does_not_change_reader_bytes(self):
  with tempfile.TemporaryDirectory() as name:
   root=pathlib.Path(name);p,entry,seeds=source_setup(root);entry['sources']['VACH']=dict(entry['sources']['VAC']);reverse={'sources':dict(reversed(list(entry['sources'].items()))),'icao':'ZZZZ'};self.assertEqual(encoded(A.automatic_seed(entry)),encoded(A.automatic_seed(reverse)));self.assertEqual(encoded(A.extract_automatic(entry)),encoded(A.extract_automatic(reverse)));self.assertEqual(encoded(V.extract_one(entry,seeds,root/'legacy')),encoded(V.extract_one(reverse,seeds,root/'legacy')))
 def test_another_pdf_never_silently_supplies_a_missing_arp(self):
  with tempfile.TemporaryDirectory() as name:
   root=pathlib.Path(name);p,entry,seeds=source_setup(root);extra=root/'with-arp.pdf';v=fixture();v['extraLines']=['LAT: 23 10 20 N LONG: 030 20 30 E'];extra.write_bytes(invented_pdf(v));entry['sources']['VAC']={'file':str(extra)};entry['sources']['VACH']={'file':str(p)};audit=A.automatic_seed(entry);self.assertIsNotNone(audit['sources']['VAC']['arp']);self.assertIsNone(audit['sources']['VACH']['arp'])

class Provenance(unittest.TestCase):
 def test_reader_stamp_has_actual_hash_schema_version_and_printed_cycle(self):
  with tempfile.TemporaryDirectory() as name:
   root=pathlib.Path(name);p,entry,seeds=source_setup(root);v=fixture();v['extraLines']=['AIRAC EFFECTIVE 2030-01-03'];p.write_bytes(invented_pdf(v));entry['sources']['VAC'].update(sha256=V.sha(p),cycle='2031-02-28');seeds['aerodromes']['ZZZZ']['VAC']['sourceSha256']=V.sha(p)
   for out in (A.automatic_seed(entry),A.extract_automatic(entry),V.extract_one(entry,seeds,root/'legacy')):
    stamp=out['readerStamp'];self.assertEqual(stamp['schema'],1);self.assertEqual(len(stamp['sources']),1);self.assertEqual(stamp['sources'][0],{'sha256':V.sha(p),'cycle':'2030-01-03','cycleStatus':'read'});self.assertTrue(stamp['reader']['version'])
 def test_caller_cycle_is_not_a_source_cycle(self):
  with tempfile.TemporaryDirectory() as name:
   root=pathlib.Path(name);p,entry,seeds=source_setup(root);entry['sources']['VAC']['cycle']='2030-01-03';out=A.extract_automatic(entry);self.assertIsNone(out['readerStamp']['sources'][0]['cycle']);self.assertIsNone(out['source']['cycle']);self.assertIsNone(out['vac']['circuitAssessments']['VAC']['cycle'])
 def test_every_read_supplement_is_hashed_and_wrong_digest_refuses(self):
  with tempfile.TemporaryDirectory() as name:
   root=pathlib.Path(name);p,entry,seeds=source_setup(root);extra=root/'extra.pdf';v=fixture();v['extraLines']=['AIRAC EFFECTIVE 2030-02-28'];extra.write_bytes(invented_pdf(v));entry['sources']['VAC']['supplements']=[{'file':str(extra),'name':'extra.pdf'}];out=A.extract_automatic(entry);self.assertEqual({s['sha256'] for s in out['readerStamp']['sources']},{V.sha(p),V.sha(extra)});notes=[n for n in out['notes'] if n.get('sourceSupplement')];self.assertTrue(notes);self.assertTrue(all(n['sha256']==V.sha(extra) and n['page']==1 for n in notes));entry['sources']['VAC']['supplements'][0]['sha256']='0'*64
   with self.assertRaisesRegex(ValueError,'digest'):A.extract_automatic(entry)
 def test_ambiguous_or_invalid_printed_cycle_stays_unknown(self):
  from vac_source_contract import source_cycle
  self.assertEqual(source_cycle(['AIRAC EFFECTIVE 2030-01-03\nAIRAC EFFECTIVE 2030-02-28']),(None,'conflict'));self.assertEqual(source_cycle(['AIRAC EFFECTIVE 2030-02-31']),(None,'unread'));self.assertEqual(source_cycle(['AMDT 2030-01-03']),(None,'unread'))

class CacheIdentity(unittest.TestCase):
 def test_cache_key_binds_bytes_reader_version_and_parameters(self):
  from vac_source_contract import reader_cache_key
  with tempfile.TemporaryDirectory() as name:
   root=pathlib.Path(name);p,entry,seeds=source_setup(root);key=reader_cache_key(entry,'vac_auto',A.CIRCUIT_READING);reordered={'sources':entry['sources'],'icao':'ZZZZ'};self.assertEqual(key,reader_cache_key(reordered,'vac_auto',A.CIRCUIT_READING));changed=copy.deepcopy(entry);changed['sources']['VAC']['name']='changed.pdf';self.assertNotEqual(key,reader_cache_key(changed,'vac_auto',A.CIRCUIT_READING));self.assertNotEqual(key,reader_cache_key(entry,'vac_auto',A.CIRCUIT_READING+1));self.assertNotEqual(key,reader_cache_key(entry,'vac_auto',A.CIRCUIT_READING,{'selection':1}))
 def test_assembler_reuses_only_exact_cache_and_force_replays_identical_facts(self):
  import contextlib,io
  with tempfile.TemporaryDirectory() as name:
   root=pathlib.Path(name);p,entry,seeds=source_setup(root);review=root/'review.json';V.write(review,{'aerodromes':{}});output=root/'products'
   with patch.object(V,'inventory',side_effect=lambda source:{'ZZZZ':copy.deepcopy(entry)}),patch.object(A,'extract_automatic',wraps=A.extract_automatic) as parser,contextlib.redirect_stdout(io.StringIO()):
    V.build(root,output,root/'legacy',['ZZZZ'],seeds_file=review);first=(output/'base/ZZZZ.json').read_bytes();V.build(root,output,root/'legacy',['ZZZZ'],seeds_file=review);self.assertEqual(parser.call_count,1);V.build(root,output,root/'legacy',['ZZZZ'],seeds_file=review,force=True);self.assertEqual(parser.call_count,2);self.assertEqual(first,(output/'base/ZZZZ.json').read_bytes());entry['sources']['VAC']['name']='new-published-name.pdf';V.build(root,output,root/'legacy',['ZZZZ'],seeds_file=review);self.assertEqual(parser.call_count,3);self.assertEqual(V.read(output/'base/ZZZZ.json')['source']['name'],'new-published-name.pdf')

class SeparateAuditFamily(unittest.TestCase):
 def test_target_is_written_from_facts_without_reading_or_copying_it_to_history(self):
  import contextlib,io
  with tempfile.TemporaryDirectory() as name:
   root=pathlib.Path(name);p,entry,seeds=source_setup(root);review=root/'review.json';V.write(review,{'aerodromes':{}});output=root/'products'
   with patch.object(V,'inventory',side_effect=lambda source:{'ZZZZ':copy.deepcopy(entry)}),contextlib.redirect_stdout(io.StringIO()):
    V.build(root,output,root/'legacy',['ZZZZ'],seeds_file=review);expected=(output/'ZZZZ.json').read_bytes();(output/'ZZZZ.json').write_text('{broken old target',encoding='utf-8');V.build(root,output,root/'legacy',['ZZZZ'],seeds_file=review)
   self.assertEqual(expected,(output/'ZZZZ.json').read_bytes());self.assertFalse((output/'history').exists())

class ReaderDoesNotWrite(unittest.TestCase):
 def test_reviewed_source_reader_has_no_asset_output_argument(self):
  import inspect,vac_reviewed
  self.assertEqual(list(inspect.signature(vac_reviewed.read).parameters),['entry','seeds'])
  with self.assertRaisesRegex(ValueError,'assembler'):V.extract_one({}, {}, assets='forbidden-product-directory')
 def test_pure_reviewed_reader_opens_only_sources_and_never_writes(self):
  import vac_reviewed
  with tempfile.TemporaryDirectory() as name:
   root=pathlib.Path(name);p,entry,seeds=source_setup(root);opened=builtins.open;pathopened=pathlib.Path.open
   def check(mode):self.assertFalse(any(c in mode for c in 'wax+'))
   def guarded(file,mode='r',*args,**kwargs):check(mode);return opened(file,mode,*args,**kwargs)
   def pathguarded(file,mode='r',*args,**kwargs):check(mode);return pathopened(file,mode,*args,**kwargs)
   with patch('builtins.open',guarded),patch.object(pathlib.Path,'open',pathguarded):out=vac_reviewed.read(entry,seeds)
   self.assertEqual(out['readerStamp']['reader'],{'name':'vac_parser.reviewed','version':V.VERSION})

class StaticReaderDeclarations(unittest.TestCase):
 def test_header_declares_the_literal_family_and_no_writes(self):
  import ast
  folder=pathlib.Path(__file__).resolve().parents[1]/'tools/report-vfr'
  for name in ('vac_auto.py','vac_reviewed.py','vac_source_contract.py'):
   header=ast.get_docstring(ast.parse((folder/name).read_text(encoding='utf-8')));self.assertIn('READS:',header);self.assertIn('WRITES: none;',header);self.assertIn('data/sia/vac/<ICAO>.json',header)
 def test_each_reader_and_schema_version_has_one_definition(self):
  import ast
  folder=pathlib.Path(__file__).resolve().parents[1]/'tools/report-vfr'
  for name,target in (('vac_auto.py','CIRCUIT_READING'),('vac_parser.py','VERSION'),('vac_source_contract.py','SOURCE_STAMP_SCHEMA')):
   tree=ast.parse((folder/name).read_text(encoding='utf-8'));found=[n for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id==target for t in n.targets)];self.assertEqual(len(found),1)

class SourceContractBounds(unittest.TestCase):
 def test_parameters_and_supplements_at_exact_limit_and_next(self):
  from vac_source_contract import reader_parameters
  entry={'icao':'ZZZZ','sources':{'VAC':{'file':'invented.pdf','padding':''}}};size=len(json.dumps(reader_parameters(entry),ensure_ascii=False));entry['sources']['VAC']['padding']='x'*(200000-size);reader_parameters(entry);entry['sources']['VAC']['padding']+='x'
  with self.assertRaises(ValueError):reader_parameters(entry)
  entry={'icao':'ZZZZ','sources':{'VAC':{'file':'invented.pdf','supplements':[{'file':f'invented-{i}.pdf'} for i in range(16)]}}};reader_parameters(entry);entry['sources']['VAC']['supplements'].append({'file':'invented-17.pdf'})
  with self.assertRaises(ValueError):reader_parameters(entry)
 def test_printed_cycle_search_at_page_text_and_total_limits(self):
  from vac_source_contract import source_cycle
  line='AIRAC EFFECTIVE 2030-01-03';text='x'*(200000-len(line)-1)+'\n'+line;self.assertEqual(source_cycle([text]),('2030-01-03','read'));self.assertEqual(source_cycle([text+'x']),(None,'unread'));pages=[text]+['x'*200000]*9;self.assertEqual(source_cycle(pages),('2030-01-03','read'));self.assertEqual(source_cycle(pages+['x']),(None,'unread'));self.assertEqual(source_cycle(['']*1999+[line]),('2030-01-03','read'));self.assertEqual(source_cycle(['']*2000+[line]),(None,'unread'))
 def test_printed_cycle_line_at_500_and_one_more(self):
  from vac_source_contract import source_cycle
  line='AIRAC EFFECTIVE 2030-01-03';line+=' '*(500-len(line));self.assertEqual(source_cycle([line]),('2030-01-03','read'));self.assertEqual(source_cycle([line+' ']),(None,'unread'))

if __name__=='__main__':unittest.main()
