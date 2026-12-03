"""Invented source vectors: preserve curves and breaks, never synthesize DCTs."""
import copy,json,sys,time,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'tools'))
import vfr_source_traces as R
import vfr_import as I

def data():return json.loads((ROOT/'tests/fixtures/vfr_source_traces/curved-traces.json').read_text(encoding='utf-8'))
def read(d=None):return R.read(**(data() if d is None else d))
def size(v):return len(R._dump(v))

class SourceTraces(unittest.TestCase):
    def test_exact_shape_purity_and_reporting_points(self):
        d=data();before=copy.deepcopy(d);v=read(d);self.assertEqual(d,before);self.assertEqual(set(v),{'points','routes','warnings'});self.assertEqual(len(v['points']),4);self.assertEqual(len(v['routes']),2);self.assertTrue(all(p['role']=='reporting_point' for p in v['points']))
    def test_curve_is_not_replaced_by_a_straight_reporting_point_join(self):
        r=read()['routes'][0];coords=r['geometry']['coordinates'];self.assertGreater(len(coords),3);self.assertGreater(max(p[1] for p in coords),coords[0][1]+.03);self.assertEqual(r['pointCodes'],['A','B']);self.assertEqual(coords[0],[10.02,50.02]);self.assertEqual(coords[-1],[10.08,50.02])
    def test_subpaths_never_bridge_the_gap(self):
        a,b=read()['routes'];self.assertEqual(a['pointCodes'],['A','B']);self.assertEqual(b['pointCodes'],['C','D']);self.assertNotEqual(a['geometry']['coordinates'][-1],b['geometry']['coordinates'][0]);self.assertEqual(len(b['geometry']['coordinates']),2)
    def test_no_fake_closure_or_direction_from_painting_order(self):
        for r in read()['routes']:
            self.assertNotEqual(r['geometry']['coordinates'][0],r['geometry']['coordinates'][-1]);self.assertEqual(r['direction'],'unknown');self.assertIsNone(r['runways']);self.assertIsNone(r['conditions']);self.assertTrue(r['geometryPartial'])
    def test_unselected_source_object_is_not_a_route(self):self.assertTrue(all('11-' in r['key'] for r in read()['routes']))
    def test_points_alone_never_create_a_line(self):
        d=data();d['native']['paths']=[];d['selections']=[];v=read(d);self.assertEqual(v['routes'],[]);self.assertEqual(len(v['points']),4);self.assertTrue(v['warnings'])
    def test_unanchored_trace_is_reported_not_connected_to_nearby_points(self):
        d=data();d['selections']=[{'object':12,'reference':'Invented selected trace','role':'published-vfr-trace'}];v=read(d);self.assertEqual(v['routes'],[]);self.assertTrue(any('no reporting point anchor' in w for w in v['warnings']))
    def test_source_endpoint_becomes_a_vertex_not_an_aerodrome_centre(self):
        d=data();d['point_bindings']=d['point_bindings'][:1];v=read(d);self.assertEqual(len(v['routes']),1);self.assertEqual(v['routes'][0]['pointCodes'][0],'A');vertex=next(p for p in v['points'] if p['role']=='intermediate_waypoint');self.assertEqual(vertex['coordinates'],[10.08,50.02]);self.assertEqual(vertex['origin'],'pdf_vector');self.assertNotIn('AD',v['routes'][0]['pointCodes'])
    def test_explicit_closed_source_is_preserved(self):
        d=data();d['native']['paths'][0]['commands']=[['m',[20,20]],['l',[80,20]],['l',[80,80]],['h']];v=read(d);r=v['routes'][0];self.assertEqual(r['geometry']['coordinates'][0],r['geometry']['coordinates'][-1])
    def test_unknown_datum_or_reference_does_not_project(self):
        for key,value in [('datum',None),('datum','ED50'),('reference','')]:
            d=data();d['calibration'][key]=value
            with self.assertRaises(ValueError):read(d)
        d=data();d['calibration']=None
        with self.assertRaises(ValueError):read(d)
    def test_top_left_units_are_converted_only_when_explicit(self):
        d=data();d['calibration']['coordinateUnits']='PDF points, origin top-left';d['calibration']['latitude']=[0,50.2,200,50];v=read(d);self.assertEqual(v['routes'],read()['routes'])
    def test_unknown_coordinate_units_are_refused(self):
        d=data();d['calibration']['coordinateUnits']='pixels'
        with self.assertRaises(ValueError):read(d)
    def test_conflicting_calibration_is_refused(self):
        d=data();d['point_bindings'][0]['coordinates'][0]+=1
        with self.assertRaises(ValueError):read(d)
    def test_calibration_must_not_extrapolate(self):
        d=data();d['calibration']['longitude']=[30,10.03,200,10.2]
        with self.assertRaises(ValueError):read(d)
    def test_duplicate_or_unknown_selection_is_refused(self):
        for selections in ([{'object':999,'reference':'Invented','role':'published-vfr-trace'}],data()['selections']*2,[{'object':11,'reference':'','role':'published-vfr-trace'}]):
            d=data();d['selections']=selections
            with self.assertRaises(ValueError):read(d)
    def test_ambiguous_point_anchor_is_refused(self):
        d=data();p=copy.deepcopy(d['point_bindings'][0]);p['code']='AA';d['point_bindings'].append(p)
        with self.assertRaises(ValueError):read(d)
    def test_duplicate_point_or_ad_binding_is_refused(self):
        for code in ('A','AD'):
            d=data();d['point_bindings'][1]['code']=code
            with self.assertRaises(ValueError):read(d)
    def test_invalid_or_nonfinite_numbers_raise_value_error(self):
        for value in (float('nan'),float('inf'),10**400):
            d=data();d['native']['paths'][0]['widthPt']=value
            with self.assertRaises(ValueError):read(d)
    def test_shared_import_contract_accepts_the_geometry_for_any_country_code(self):
        v=read()
        for icao in ('EDZZ','EGZZ','EIZZ','LFZZ','LIZZ','LEZZ','CYZZ','EPZZ'):
            compiled={'schemaVersion':'2.0','aerodromes':[{'icao':icao,'points':v['points'],'routes':v['routes'],'instructions':[]}]};self.assertEqual(I._check(compiled),[])
    def test_exact_input_budget_and_one_over(self):
        d=data();d['native']['padding']='';n=size([d['native'],d['point_bindings'],d['selections'],d['calibration']]);d['native']['padding']='x'*(R.MAX_INPUT_CHARS-n);started=time.monotonic();self.assertTrue(read(d)['routes']);self.assertLess(time.monotonic()-started,5);d['native']['padding']+='x'
        with self.assertRaises(ValueError):read(d)
    def test_exact_output_budget_and_one_less(self):
        v=read();limit=size(v)
        with patch.object(R,'MAX_OUTPUT_CHARS',limit):self.assertEqual(read(),v)
        with patch.object(R,'MAX_OUTPUT_CHARS',limit-1):
            with self.assertRaises(ValueError):read()
    def test_output_point_route_and_geometry_bounds(self):
        for name,value in [('MAX_POINTS',3),('MAX_ROUTES',1),('MAX_GEOMETRY',2),('MAX_SAMPLES',2)]:
            with patch.object(R,name,value):
                with self.assertRaises(ValueError):read()
    def test_aerodrome_or_manual_vertices_cannot_masquerade_as_report_points(self):
        for field,value in [('role','aerodrome_reference_point'),('origin','manual')]:
            d=data();d['point_bindings'][0][field]=value
            with self.assertRaises(ValueError):read(d)
    def test_raster_is_not_claimed_as_a_vector_route(self):
        d=data();d['native']['paths']=None
        with self.assertRaises(ValueError):read(d)
    def test_actual_selection_limit_and_one_over(self):
        d=data();template=d['native']['paths'][0];d['native']['paths']=[];d['selections']=[]
        for k in range(R.MAX_SELECTIONS):
            path=copy.deepcopy(template);path['object']=k;d['native']['paths'].append(path);d['selections'].append({'object':k,'reference':'Invented drawn route','role':'published-vfr-trace'})
        self.assertEqual(len(read(d)['routes']),R.MAX_SELECTIONS*2);d['selections'].append({'object':9999,'reference':'Invented','role':'published-vfr-trace'})
        with self.assertRaises(ValueError):read(d)
    def test_actual_reporting_point_limit_and_one_over(self):
        d=data()
        for k in range(R.MAX_POINTS-len(d['point_bindings'])):d['point_bindings'].append({'code':'RP'+str(k),'pdfXY':[150,150],'coordinates':[10.15,50.15],'role':'reporting_point','origin':'published'})
        self.assertEqual(len(read(d)['points']),R.MAX_POINTS);d['point_bindings'].append({'code':'TOOMANY','pdfXY':[150,150],'coordinates':[10.15,50.15],'role':'reporting_point','origin':'published'})
        with self.assertRaises(ValueError):read(d)
    def test_actual_route_limit_and_one_over(self):
        d=data();commands=[['m',[20,20]],['l',[80,20]]];d['native']['paths'][0]['commands']=commands*R.MAX_ROUTES;self.assertEqual(len(read(d)['routes']),R.MAX_ROUTES);d['native']['paths'][0]['commands']+=commands
        with self.assertRaises(ValueError):read(d)
    def test_actual_per_route_geometry_limit_and_one_over(self):
        d=data();d['native']['paths'][0]['commands']=[['m',[20,20]]]+[['l',[20+60*k/(R.MAX_GEOMETRY-1),20]] for k in range(1,R.MAX_GEOMETRY)];self.assertEqual(len(read(d)['routes'][0]['geometry']['coordinates']),R.MAX_GEOMETRY);d['native']['paths'][0]['commands'].append(['l',[80,20]])
        with self.assertRaises(ValueError):read(d)
    def test_actual_total_sample_limit_and_one_over(self):
        d=data();line=[['m',[20,20]]]+[['l',[20+60*k/(R.MAX_GEOMETRY-1),20]] for k in range(1,R.MAX_GEOMETRY)]
        d['native']['paths'][0]['commands']=line*(R.MAX_SAMPLES//R.MAX_GEOMETRY)
        self.assertEqual(sum(len(r['geometry']['coordinates']) for r in read(d)['routes']),R.MAX_SAMPLES)
        d['native']['paths'][0]['commands']+=[['m',[20,20]],['l',[80,20]]]
        with self.assertRaises(ValueError):read(d)
    def test_generated_vertices_also_count_in_actual_output_point_limit(self):
        d=data();d['native']['paths'][0]['commands']=[['m',[20,20]],['l',[90,20]]]
        for k in range(R.MAX_POINTS-1-len(d['point_bindings'])):d['point_bindings'].append({'code':'RP'+str(k),'pdfXY':[150,150],'coordinates':[10.15,50.15],'role':'reporting_point','origin':'published'})
        self.assertEqual(len(read(d)['points']),R.MAX_POINTS)
        d['native']['paths'][0]['commands']+=[['m',[20,20]],['l',[91,20]]]
        with self.assertRaises(ValueError):read(d)
    def test_selection_bound(self):
        with patch.object(R,'MAX_SELECTIONS',1):self.assertTrue(read()['routes'])
        with patch.object(R,'MAX_SELECTIONS',0):
            with self.assertRaises(ValueError):read()

if __name__=='__main__':unittest.main()
