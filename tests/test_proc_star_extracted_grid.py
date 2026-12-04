"""Invented actual-extractor STAR grids, unknown symbol evidence and bounds."""
import copy,json,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'tools'),str(ROOT/'tests')]
import proc_star_route_grid as R
import proc_geometry as G
FOLDER=ROOT/'tests/fixtures/procedure_authors/star_extracted_grid'
def data():return json.loads((FOLDER/'extracted.json').read_text(encoding='utf-8'))
def read(d):return R.read(d['rows'],native=d['native'])
class ExtractedSTAR(unittest.TestCase):
    def test_actual_split_grid_retains_routes_positions_and_symbol_evidence(self):
        d=data();before=copy.deepcopy(d);v=read(d);self.assertEqual(d,before);self.assertEqual(len(v['tables']),2);self.assertNotIn('refused',v)
        t=v['tables'][0];self.assertEqual([p['id'] for p in t['legs']],['ZENAA','ZENAB']);self.assertAlmostEqual(t['legs'][1]['lat'],58+1/60,places=6);self.assertEqual(t['legs'][1]['nm'],1)
        self.assertEqual(t['chart_data']['pointMarkers'],[{'point':0,'text':'(cid:17)'},{'point':1,'text':'(cid:17)'}]);self.assertIn('cells',t['partial']['unread']);self.assertTrue(any('ZENAA 1A: ZENAB unread reporting symbol cell: (cid:17)' in w for w in v['warnings']));self.assertEqual(G.check_legs(t['legs'])['gaps'],[])
    def test_encoded_marker_never_grants_reporting_role_or_repaired_identity(self):
        d=data();d['native']['tables'][0]['rows'][2][1]=d['native']['tables'][0]['rows'][2][1].replace('ZENAB','TEST VOR/DME');t=read(d)['tables'][0];p=t['legs'][1];self.assertIsNone(p['id']);self.assertIsNone(p['lat']);self.assertEqual(p['remark'],'TEST VOR/DME');self.assertNotIn('role',p)
    def test_orphan_or_repeated_symbol_refuses_only_its_named_route(self):
        for edit in (lambda s:s+'\n(cid:19)',lambda s:s.replace('(cid:17)','(cid:17)\n(cid:18)',1)):
            d=data();d['native']['tables'][0]['rows'][2][1]=edit(d['native']['tables'][0]['rows'][2][1]);v=read(d);self.assertEqual(v['refused'],['ZENAA 1A']);self.assertEqual([t['name'] for t in v['tables']],['ZENAC 2B'])
    def test_nonuniform_symbol_pattern_is_not_opportunistically_cleaned(self):
        for edit in (lambda s:s.replace('(cid:17)\n','',1),lambda s:s.replace('(cid:17)','(cid:18)',1)):
            d=data();d['native']['tables'][0]['rows'][2][1]=edit(d['native']['tables'][0]['rows'][2][1]);self.assertEqual(read(d)['refused'],['ZENAA 1A'])
    def test_unknown_text_is_not_discarded_as_a_marker(self):
        d=data();d['native']['tables'][0]['rows'][2][1]=d['native']['tables'][0]['rows'][2][1].replace('(cid:17)','unknown text',1);self.assertIn('ZENAA 1A',read(d)['refused'])
    def test_no_datum_or_coordinate_appendix_is_invented(self):
        d=data();d['rows']=[r for r in d['rows'] if r!='Coordinates (WGS84)'];self.assertTrue(all(p['lat'] is None for t in read(d)['tables'] for p in t['legs']))
    def test_actual_256_points_with_markers_then_257_refuses_route(self):
        def many(n):
            d=data();t=d['native']['tables'][0];t['rows']=t['rows'][:2]+[['ZENAA 1A','ZENAA ONE ALPHA\n'+'\n'.join(x for i in range(n) for x in ('(cid:17)','Z'+str(i).zfill(5))),'\n'.join(['000']*(n-1)),'\n'.join(['1.0']*(n-1)),'\n'.join(['6400 FT']*(n-1)),'']];edges=[0,100,300,380,460,600,800];t['boxes']=[[[edges[c],i*30,edges[c+1],(i+1)*30] for c in range(6)] for i in range(3)];t['bbox']=[0,0,800,90];return d
        v=read(many(256));self.assertEqual(len(v['tables'][0]['legs']),256);self.assertEqual(len(v['tables'][0]['chart_data']['pointMarkers']),256)
        v=read(many(257));self.assertEqual(v['tables'],[]);self.assertEqual(v['refused'],['ZENAA 1A'])
    def test_common_record_marks_only_unread_symbol_route(self):
        import proc_records as P
        d=data();d['native']['tables'][0]['rows'][5][1]=d['native']['tables'][0]['rows'][5][1].replace('(cid:17)\n','');v=read(d);records,warnings=P.records_uk_app('ZZZZ',v,'invented.pdf','2030-01-01')
        self.assertIn('unread',G.codes_of(records[0]));self.assertNotIn('unread',G.codes_of(records[1]));self.assertEqual(records[0]['status'],'doubt');self.assertNotIn('pointMarkers',records[0].get('chart_data',{}))
    def test_exact_output_with_repeated_marker_evidence_and_one_under(self):
        d=data();v=read(d);size=len(R.dump(v))
        with patch.object(R,'MAX_OUTPUT_CHARS',size):self.assertEqual(read(d),v)
        with patch.object(R,'MAX_OUTPUT_CHARS',size-1):
            with self.assertRaises(ValueError):read(d)
    def test_actual_pdf_guard_grid_child_needs_no_manual_cell_adapter(self):
        import pdf_guard
        versions=pdf_guard.versions(['pypdf','pdfplumber','pdfminer.six','Pillow'])
        if any(pdf_guard.judge(k,v)!='ok' for k,v in versions.items()):self.skipTest('declared optional PDF libraries unavailable')
        upload=ROOT/'data/local/upload';upload.mkdir(parents=True,exist_ok=True)
        with tempfile.NamedTemporaryFile(prefix='invented-star-',suffix='.pdf',dir=upload,delete=False) as f:f.write((FOLDER/'invented.pdf').read_bytes());path=Path(f.name)
        try:
            texts=pdf_guard.read_text(str(ROOT/'data'),str(path),count=1,timeout=30)['texts'][0]
            native=json.loads(pdf_guard.read_text(str(ROOT/'data'),str(path),count=1,timeout=30,child=str(ROOT/'tools/pdf_grid_child.py'))['texts'][0])
            self.assertIn('(cid:17)',str(native));v=R.read(texts.splitlines(),native=native);self.assertEqual(len(v['tables']),1);t=v['tables'][0];self.assertEqual([p['id'] for p in t['legs']],['ZENAA','ZENAB']);self.assertIsNotNone(t['legs'][1]['lat']);self.assertEqual(G.check_legs(t['legs'])['gaps'],[]);self.assertIn('cells',t['partial']['unread'])
        finally:path.unlink(missing_ok=True)
if __name__=='__main__':unittest.main()
