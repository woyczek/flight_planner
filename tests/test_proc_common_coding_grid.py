"""Invented Common coding cells, inline DMS and source RF evidence."""
import copy,json,sys,time,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'tools'))
import proc_common_coding_grid as R
import proc_geometry as G
import proc_arc as A

def data():return json.loads((ROOT/'tests/fixtures/procedure_authors/common_coding_grid/coding.json').read_text(encoding='utf-8'))
def read(d=None):return R.read(**(data() if d is None else d))
def body(d):return d['native']['tables'][0]['rows']

class CommonCoding(unittest.TestCase):
    def test_exact_shape_purity_and_identity(self):
        d=data();before=copy.deepcopy(d);v=read(d);self.assertEqual(d,before);self.assertEqual(set(v),{'kind','tables','warnings'});t=v['tables'][0];self.assertEqual((v['kind'],t['kind'],t['name'],t['runways']),('SID','SID','ZENDD 2K',['23L']));self.assertEqual(set(t),{'title','kind','name','runways','transition','legs','partial','chart_data'});self.assertEqual(set(t['legs'][0]),{'id','leg','lat','lon','alt','kt','crs','true','nm','turn','over','remark'})
    def test_tf_geometry_uses_shared_checker(self):
        check=G.check_legs(read()['tables'][0]['legs']);self.assertEqual(check['compared'],1);self.assertEqual(check['gaps'],[])
    def test_rf_is_preserved_and_arc_evidence_passes_shared_geometry(self):
        t=read()['tables'][0];a,b=t['legs'][:2];arc=t['chart_data']['rfArcs'][0];center=arc['centre'];r=A.develop((center['lat'],center['lon']),(a['lat'],a['lon']),(b['lat'],b['lon']),arc['turn'],arc['radiusNM'],b['nm']);self.assertEqual(b['leg'],'RF');self.assertEqual(r['gaps'],[]);self.assertGreater(len(r['points']),2);self.assertIn('rf-arc-interpretation',t['partial']['unread']);self.assertNotIn('center',b)
    def test_typed_altitude_speed_and_flyover(self):
        p=read()['tables'][0]['legs'];self.assertEqual(p[1]['alt'],{'type':'min','ft':6400});self.assertEqual(p[1]['kt'],230);self.assertEqual(p[2]['alt'],{'type':'min','ft':9000});self.assertFalse(p[1]['over'])
    def test_missing_datum_does_not_infer_wgs84(self):
        d=data();d['rows'].remove('Datum WGS84');t=read(d)['tables'][0];self.assertTrue(all(p['lat'] is None for p in t['legs']));self.assertIsNone(t['chart_data']['rfArcs'][0]['centre']['lat'])
    def test_table_and_document_datums_must_agree(self):
        d=data();body(d)[0][3]='Coordinates (WGS84)';self.assertIsNotNone(read(d)['tables'][0]['legs'][0]['lat']);d['rows']+=['Datum ED50']
        with self.assertRaises(ValueError):read(d)
    def test_invalid_coordinate_is_unknown_with_structured_cells(self):
        d=data();body(d)[1][3]='N 58 99 00.00 E 011 00 00.00';v=read(d);self.assertIsNone(v['tables'][0]['legs'][0]['lat']);self.assertIn('cells',v['tables'][0]['partial']['unread'])
    def test_conflicting_positions_invalidate_all_occurrences(self):
        d=data();body(d)[3][2]='ZENAA';t=read(d)['tables'][0];self.assertIsNone(t['legs'][0]['lat']);self.assertIsNone(t['legs'][2]['lat']);self.assertIn('cells',t['partial']['unread'])
    def test_unsigned_or_unsupported_cells_stay_unknown_and_scoped(self):
        for col,value,key in [(5,'(T999.0) 357','crs'),(6,'unknown','nm'),(8,'5000','alt'),(9,'230','kt')]:
            d=data();body(d)[3][col]=value;v=read(d);self.assertIsNone(v['tables'][0]['legs'][2][key]);self.assertIn('cells',v['tables'][0]['partial']['unread']);self.assertTrue(any('ZENDD 2K: ZENAC unread' in w and value in w for w in v['warnings']))
    def test_bad_arc_is_retained_as_rf_with_unread_warning(self):
        d=data();body(d)[2][11]='ARC center: ZENCT unknown';t=read(d)['tables'][0];self.assertEqual(t['legs'][1]['leg'],'RF');self.assertEqual(t['chart_data']['rfArcs'],[]);self.assertIn('cells',t['partial']['unread'])
    def test_unknown_branch_or_terminator_refuses_named_route(self):
        for col,value in [(0,'Transition'),(1,'XX')]:
            d=data();body(d)[2][col]=value;v=read(d);self.assertEqual(v['tables'],[]);self.assertEqual(v['refused'],['ZENDD 2K'])
    def test_no_physical_cell_is_not_an_empty_printed_cell(self):
        d=data();body(d)[2][8]=None;d['native']['tables'][0]['boxes'][2][8]=None;self.assertEqual(read(d)['refused'],['ZENDD 2K'])
    def test_empty_and_dash_cells_are_absent_not_unread(self):
        d=data();body(d)[3][8:10]=['','-'];self.assertNotIn('cells',read(d)['tables'][0]['partial']['unread'])
    def test_no_text_fallback_or_sia_registration(self):
        with self.assertRaises(ValueError):R.read(data()['rows'])
        self.assertTrue(R.detect(data()['rows']));d=data();d['rows']=[r.replace('ROUTES (SID)','INSTRUMENT APPROACH') for r in d['rows']];self.assertEqual(read(d)['tables'],[])
    def test_ambiguous_names_kind_and_runways_refuse(self):
        for row in ['ZENZZ 1A','ROUTES (STAR)','RWY 05R']:
            d=data();d['rows'].append(row)
            with self.assertRaises(ValueError):read(d)
    def test_unknown_navigation_or_flyover_does_not_become_fact(self):
        for col,value in [(4,'Z'),(7,'Both'),(10,'RNP by clearance')]:
            d=data();body(d)[3][col]=value;self.assertIn('cells',read(d)['tables'][0]['partial']['unread'])
    def test_exact_native_input_bound_and_one_over(self):
        d=data();d['native']['padding']='';n=len(R.dump(d['native']));d['native']['padding']='x'*(R.MAX_INPUT_CHARS-n);started=time.monotonic();self.assertTrue(read(d)['tables']);self.assertLess(time.monotonic()-started,5);d['native']['padding']+='x'
        with self.assertRaises(ValueError):read(d)
    def test_exact_output_bound_for_success_and_refusal(self):
        for refusal in (False,True):
            d=data()
            if refusal:body(d)[2][1]='XX'
            v=read(d);limit=len(R.dump(v))
            with patch.object(R,'MAX_OUTPUT_CHARS',limit):self.assertEqual(read(d),v)
            with patch.object(R,'MAX_OUTPUT_CHARS',limit-1):
                with self.assertRaises(ValueError):read(d)
    def test_leg_bound(self):
        with patch.object(R,'MAX_LEGS',3):self.assertTrue(read()['tables'])
        with patch.object(R,'MAX_LEGS',2):
            with self.assertRaises(ValueError):read()
    def test_hyphenated_flyover_header_is_not_a_different_unit(self):
        d=data();body(d)[0][4]='Fly-\nover';self.assertTrue(read(d)['tables'])
    def test_shared_center_conflict_is_unknown_not_repaired(self):
        d=data();body(d)[2][11]=body(d)[2][11].replace('ZENCT','ZENAA');t=read(d)['tables'][0];self.assertIsNone(t['legs'][0]['lat']);self.assertIsNone(t['chart_data']['rfArcs'][0]['centre']['lat']);self.assertIn('cells',t['partial']['unread'])
    def test_actual_cell_limit_and_one_over(self):
        d=data();body(d)[3][11]='x'*R.MAX_CELL;self.assertTrue(read(d)['tables']);body(d)[3][11]+='x'
        with self.assertRaises(ValueError):read(d)
    def test_actual_leg_limit_and_one_over(self):
        d=data();t=d['native']['tables'][0];t['rows']+= [copy.deepcopy(t['rows'][3]) for _ in range(R.MAX_LEGS-3)];d['native']['height']=10000;t['bbox']=[0,0,1200,10000];t['boxes']=[[[c*100,k*30,(c+1)*100,(k+1)*30] for c in range(12)] for k in range(len(t['rows']))];self.assertEqual(len(read(d)['tables'][0]['legs']),R.MAX_LEGS);t['rows'].append(copy.deepcopy(t['rows'][-1]));k=len(t['rows'])-1;t['boxes'].append([[c*100,k*30,(c+1)*100,(k+1)*30] for c in range(12)])
        with self.assertRaises(ValueError):read(d)
    def test_actual_table_limit_and_one_over(self):
        d=data();empty={'bbox':[0,0,1200,500],'rows':[],'boxes':[]};d['native']['tables']+=[copy.deepcopy(empty) for _ in range(R.MAX_TABLES-1)];self.assertTrue(read(d)['tables']);d['native']['tables'].append(empty)
        with self.assertRaises(ValueError):read(d)
    def test_invalid_nonfinite_dimensions_and_values_refuse(self):
        for value in (float('nan'),float('inf'),10**400):
            d=data();d['native']['width']=value
            with self.assertRaises(ValueError):read(d)
    def test_native_unknown_units_never_become_nm(self):
        d=data();body(d)[0][6]='Distance (KM)'
        with self.assertRaises(ValueError):read(d)
    def test_duplicate_physical_heading_refuses(self):
        d=data();t=d['native']['tables'][0];t['rows'].append(copy.deepcopy(t['rows'][0]));t['boxes'].append(copy.deepcopy(t['boxes'][0]))
        with self.assertRaises(ValueError):read(d)

if __name__=='__main__':unittest.main()
