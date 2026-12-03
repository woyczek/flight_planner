"""Invented six-column STAR grids: positions, unread cells and refused routes."""
import copy,json,sys,time,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'tools'))
import proc_star_route_grid as R
import proc_geometry as G

def data():return json.loads((ROOT/'tests/fixtures/procedure_authors/star_route_grid/star.json').read_text(encoding='utf-8'))
def read(d=None):return R.read(**(data() if d is None else d))
def body(d):return d['native']['tables'][0]['rows']

class StarGrid(unittest.TestCase):
    def test_exact_shape_and_purity(self):
        d=data();before=copy.deepcopy(d);v=read(d);self.assertEqual(d,before);self.assertEqual(set(v),{'kind','tables','warnings'});self.assertEqual(v['kind'],'STAR');self.assertEqual(len(v['tables']),2);self.assertEqual(set(v['tables'][0]),{'title','kind','name','runways','transition','legs','partial','chart_data'});self.assertEqual(set(v['tables'][0]['legs'][0]),{'id','leg','lat','lon','alt','kt','crs','true','nm','over','remark'})
    def test_split_headings_and_typographical_crusing_are_structural(self):
        self.assertTrue(R.detect(data()['rows']));d=data();body(d)[0][4]='MNM IFR Cruising Level';self.assertEqual(len(read(d)['tables']),2)
    def test_positions_and_printed_course_distance_agree(self):
        for table in read()['tables']:
            checked=G.check_legs(table['legs']);self.assertEqual(checked['gaps'],[]);self.assertEqual(checked['compared'],len(table['legs'])-1)
    def test_minimum_header_gives_unsigned_altitude_minimum(self):
        a,b=read()['tables'];self.assertEqual(a['legs'][1]['alt'],{'type':'min','ft':5000});self.assertEqual(b['legs'][1]['alt'],{'type':'min','ft':6000})
    def test_abbreviated_runways_expand_only_printed_numbers(self):self.assertEqual(read()['tables'][0]['runways'],['05L','05R','23L','23R'])
    def test_no_native_text_fallback(self):
        with self.assertRaises(ValueError):R.read(data()['rows'])
    def test_sid_or_unknown_units_never_become_star(self):
        d=data();d['rows']=[r.replace('(STAR)','(SID)') for r in d['rows']];self.assertEqual(read(d)['tables'],[])
        d=data();body(d)[0][3]='Dist KM';self.assertEqual(read(d)['tables'],[])
    def test_malformed_runway_never_invents_one(self):
        d=data();d['rows']=[r.replace('05L/R, 23L/R','99L/R') for r in d['rows']]
        with self.assertRaises(ValueError):read(d)
    def test_unknown_datum_keeps_every_position_unknown(self):
        d=data();d['rows']=[r.replace('Coordinates (WGS84)','Coordinates') for r in d['rows']];v=read(d);self.assertTrue(all(p['lat'] is None for t in v['tables'] for p in t['legs']));self.assertTrue(all('positions' in t['partial']['unread'] for t in v['tables']))
    def test_conflicting_position_invalidates_all_occurrences(self):
        d=data();d['rows'].append('ZENAB 59°01’00.00”N – 011°00’00.00”E');self.assertIsNone(read(d)['tables'][0]['legs'][1]['lat'])
    def test_untyped_cell_is_none_and_structured_cells_with_scoped_warning(self):
        for col,value,key in [(2,'999','crs'),(3,'unknown','nm'),(4,'5000 ATC','alt')]:
            d=data();body(d)[1][col]=value;v=read(d);self.assertIsNone(v['tables'][0]['legs'][1][key]);self.assertIn('cells',v['tables'][0]['partial']['unread']);self.assertTrue(any('ZENAA 1A: ZENAB unread' in w and value in w for w in v['warnings']));self.assertNotIn('cells',v['tables'][1]['partial']['unread'])
    def test_dash_is_absent_not_unread_printed_value(self):
        d=data();body(d)[1][2:5]=['-','-','-'];v=read(d);self.assertNotIn('cells',v['tables'][0]['partial']['unread'])
    def test_count_failure_refuses_named_route_keeps_other(self):
        d=data();body(d)[1][1]+='\nZENZZ';v=read(d);self.assertEqual(v['refused'],['ZENAA 1A']);self.assertEqual([t['name'] for t in v['tables']],['ZENAC 2B'])
    def test_unresolved_navaid_and_dme_are_not_guessed(self):
        for value in ('INVENTED VOR/DME','15.0 DME TSD'):
            d=data();body(d)[1][1]='ZENAA ONE ALPHA\nZENAA\n'+value;v=read(d);p=v['tables'][0]['legs'][1];self.assertIsNone(p['id']);self.assertIsNone(p['lat']);self.assertEqual(p['remark'],value);self.assertIn('cells',v['tables'][0]['partial']['unread'])
    def test_explicit_navaid_identifier_is_preserved(self):
        d=data();body(d)[1][1]='ZENAA ONE ALPHA\nZENAA\nTEST VOR/DME (TSD)';self.assertEqual(read(d)['tables'][0]['legs'][1]['id'],'TSD')
    def test_remarks_never_supply_course_or_distance(self):
        d=data();body(d)[1][5]='999 999 99999';self.assertEqual(read(d)['tables'][0]['legs'][1]['nm'],1)
    def test_duplicate_identity_refuses_page(self):
        d=data();body(d)[2][0]='ZENAA 1A'
        with self.assertRaises(ValueError):read(d)
    def test_missing_and_inverted_boxes_refuse(self):
        for box in (None,[100,20,0,120],[0,20,100,float('nan')],[0,20,100,10**400]):
            d=data();d['native']['tables'][0]['boxes'][1][0]=box
            with self.assertRaises(ValueError):read(d)
    def test_cells_cannot_overlap_or_leave_table(self):
        for box in ([50,120,350,220],[0,120,900,220]):
            d=data();d['native']['tables'][0]['boxes'][1][1]=box
            with self.assertRaises(ValueError):read(d)
    def test_orphan_rows_and_unknown_route_identity_refuse(self):
        for name in ('','unknown'):
            d=data();body(d)[1][0]=name
            with self.assertRaises(ValueError):read(d)
    def test_exact_text_input_bound_and_one_over(self):
        d=data();d['rows'].append('');n=sum(map(len,d['rows']));d['rows'][-1]='x'*(R.MAX_TEXT_CHARS-n);self.assertTrue(read(d)['tables']);d['rows'][-1]+='x'
        with self.assertRaises(ValueError):read(d)
    def test_exact_native_json_bound_and_one_over(self):
        d=data();d['native']['padding']='';n=len(R.dump(d['native']));d['native']['padding']='x'*(R.MAX_INPUT_CHARS-n);started=time.monotonic();self.assertTrue(read(d)['tables']);self.assertLess(time.monotonic()-started,5);d['native']['padding']+='x'
        with self.assertRaises(ValueError):read(d)
    def test_exact_output_bound_for_tables_warnings_and_refusals(self):
        for refused in (False,True):
            d=data()
            if refused:body(d)[1][1]+='\nZENZZ'
            v=read(d);limit=len(R.dump(v))
            with patch.object(R,'MAX_OUTPUT_CHARS',limit):self.assertEqual(read(d),v)
            with patch.object(R,'MAX_OUTPUT_CHARS',limit-1):
                with self.assertRaises(ValueError):read(d)
    def test_row_cell_table_route_and_leg_limits(self):
        for name,value in [('MAX_TABLES',0),('MAX_GRID_ROWS',2),('MAX_ROUTES',1)]:
            with patch.object(R,name,value):
                with self.assertRaises(ValueError):read()
        with patch.object(R,'MAX_LEGS',2):self.assertIn('ZENAC 2B',read()['refused'])
        with patch.object(R,'MAX_CELL',10):
            with self.assertRaises(ValueError):read()
    def test_spoken_name_may_differ_from_route_abbreviation(self):
        d=data();body(d)[1][1]=body(d)[1][1].replace('ZENAA ONE ALPHA','INVENTED STATION ONE ALPHA');self.assertEqual(len(read(d)['tables']),2)
    def test_explicit_blank_cells_remain_unknown_without_cells_warning(self):
        d=data();body(d)[1][2:5]=['','',''];v=read(d);self.assertEqual(len(v['tables']),2);self.assertNotIn('cells',v['tables'][0]['partial']['unread'])
    def test_point_markers_do_not_invent_roles(self):
        d=data();body(d)[1][1]=body(d)[1][1].replace('\nZENAB','\n▲ ZENAB');self.assertEqual(read(d)['tables'][0]['legs'][1]['id'],'ZENAB')
    def test_actual_cell_bound_and_one_over(self):
        d=data();body(d)[1][5]='x'*R.MAX_CELL;self.assertTrue(read(d)['tables']);body(d)[1][5]+='x'
        with self.assertRaises(ValueError):read(d)
    def test_actual_text_row_bound_and_one_over(self):
        d=data();d['rows']+=['']*(R.MAX_ROWS-len(d['rows']));self.assertTrue(read(d)['tables']);d['rows'].append('')
        with self.assertRaises(ValueError):read(d)
    def test_actual_table_bound_and_one_over(self):
        d=data();empty={'bbox':[0,0,800,400],'rows':[],'boxes':[]};d['native']['tables']+=[copy.deepcopy(empty) for _ in range(R.MAX_TABLES-1)];self.assertTrue(read(d)['tables']);d['native']['tables'].append(empty)
        with self.assertRaises(ValueError):read(d)
    def test_actual_route_limit_and_one_over(self):
        d=data();t=d['native']['tables'][0];template=t['rows'][1];t['rows']=t['rows'][:1]+[copy.deepcopy(template) for _ in range(R.MAX_ROUTES)];d['native']['height']=10000;t['bbox']=[0,0,800,10000]
        for k,r in enumerate(t['rows'][1:]):r[0]='A'+str(k).zfill(5)+' 1A';r[1]='ZENAA\nZENAB'
        edges=[0,100,300,380,460,600,800];t['boxes']=[[[edges[c],k*40,edges[c+1],(k+1)*40] for c in range(6)] for k in range(len(t['rows']))];self.assertEqual(len(read(d)['tables']),R.MAX_ROUTES)
        t['rows'].append(copy.deepcopy(template));t['rows'][-1][0]='B00000 1A';k=len(t['rows'])-1;t['boxes'].append([[edges[c],k*40,edges[c+1],(k+1)*40] for c in range(6)])
        with self.assertRaises(ValueError):read(d)
    def test_actual_leg_limit_and_one_over(self):
        d=data();r=body(d)[1];r[1]='\n'.join('P'+str(k).zfill(4) for k in range(R.MAX_LEGS));r[2]='\n'.join(['000']*(R.MAX_LEGS-1));r[3]='\n'.join(['1.0']*(R.MAX_LEGS-1));r[4]='\n'.join(['5000']*(R.MAX_LEGS-1));self.assertEqual(len(read(d)['tables'][0]['legs']),R.MAX_LEGS)
        r[1]+='\nP9999';r[2]+='\n000';r[3]+='\n1.0';r[4]+='\n5000';self.assertIn('ZENAA 1A',read(d)['refused'])
    def test_actual_physical_row_limit_and_one_over(self):
        d=data();t=d['native']['tables'][0];t['rows'] += [[None]*6 for _ in range(R.MAX_GRID_ROWS-len(t['rows']))];t['boxes'] += [[None]*6 for _ in range(R.MAX_GRID_ROWS-len(t['boxes']))];self.assertTrue(read(d)['tables']);t['rows'].append([None]*6);t['boxes'].append([None]*6)
        with self.assertRaises(ValueError):read(d)
    def test_no_state_status_or_geometry_policy_is_produced(self):
        v=read();self.assertNotIn('state',v)
        for t in v['tables']:
            self.assertNotIn('status',t);self.assertNotIn('doubt',t);self.assertNotIn('geometry',t)

if __name__=='__main__':unittest.main()
