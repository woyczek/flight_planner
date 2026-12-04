"""Invented restricted-route grids: contract, physical cells and source scope."""
import copy,json,sys,time,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'tools'),str(ROOT/'tests')]
from aip.readers import restricted_grid as R
from aip.common import Refusal,convert
from aip.sets import Rule
from restricted_grid_fixtures import document,point,ruled

def read(d):return R.read(d['texts'],d['profile'],native=d['native'])
def change(d,page,row,col,value):
    old=d['native'][page-1]['tables'][0]['rows'][row][col];d['native'][page-1]['tables'][0]['rows'][row][col]=value
    if old:d['texts'][page-1]=d['texts'][page-1].replace(old,value or '')
class RestrictedGrid(unittest.TestCase):
    def test_stored_invented_fixture_and_reference(self):
        folder=ROOT/'tests/fixtures/aip_restricted_grid';refs=json.loads((folder/'sources.json').read_text(encoding='utf-8'));self.assertTrue(refs['sample.json'].endswith("Aucune valeur n'est réelle."));self.assertEqual(len(read(json.loads((folder/'sample.json').read_text(encoding='utf-8')))['segments']),2)
    def test_repeated_point_retains_each_remark(self):
        d=document(routes=2);change(d,2,5,9,'First access note');change(d,3,5,9,'Second access note');v=read(d)
        point=next(p for p in v['points'] if p['id']=='Z00000');self.assertIn('First access note',point['remarks']);self.assertIn('Second access note',point['remarks'])
        self.assertEqual([e['publishedUsage']['fromPointRemarks'] for e in v['segments']],['First access note','Second access note'])
    def test_cross_page_context_preserves_leg_and_endpoint_pages(self):
        d=document(route_pages=2);a,b=d['native'][1:];rows=a['tables'][0]['rows']+[b['tables'][0]['rows'][4]]
        a['tables']=[ruled(rows,[(0,0,1,2),(0,2,1,8),(1,0,1,2),(1,2,1,4),(1,6,1,3),(2,0,2,2),(2,3,2,1),(2,4,2,1),(2,5,2,1),(2,6,1,2),(2,8,2,1),(2,9,2,1),(4,0,1,2),(4,2,1,8),(5,2,1,4),(5,6,1,3),(6,0,1,2),(7,2,1,4),(7,6,1,3),(8,0,1,2)])]
        b['tables']=[ruled(b['tables'][0]['rows'][:4]+b['tables'][0]['rows'][5:],[(0,0,1,2),(0,2,1,8),(1,0,1,2),(1,2,1,4),(1,6,1,3),(2,0,2,2),(2,3,2,1),(2,4,2,1),(2,5,2,1),(2,6,1,2),(2,8,2,1),(2,9,2,1),(4,2,1,4),(4,6,1,3)])]
        for page,label in [(a,'Leg access context'),(b,'Endpoint context')]:
            page['context'].append({'text':label,'box':[1,1,80,10]})
            d['texts'][page['page']-1]='\n'.join(['AIP MODELSTATE','MODEL AIS','ENR 3.3 - '+str(page['page'])]+[v for row in page['tables'][0]['rows'] for v in row if isinstance(v,str) and v]+[label,'AIRAC AMDT 001 2030','AIRAC 01 JAN 2030'])
        usage=read(d)['segments'][1]['publishedUsage'];self.assertEqual((usage['startPage'],usage['endPage']),(2,3));self.assertIn('Endpoint context',[w['text'] for w in usage['pageContext']]);self.assertIn('Leg access context',[w['text'] for w in usage['legPageContext']])
    def test_exact_shape_purity_and_positions(self):
        d=document();before=copy.deepcopy(d);v=read(d);self.assertEqual(d,before);self.assertEqual(set(v),{'points','segments','extra','stats'});self.assertEqual(len(v['segments']),1)
        a,b=v['points'];self.assertEqual((a['lat'],a['lon']),(45,10));self.assertAlmostEqual(b['lat'],45+1/60,places=6)
        self.assertEqual(set(R.identify(d['texts'],d['profile'])),{'part','pages','amendments','latest'});self.assertTrue(all(type(v) is int for v in v['stats'].values()))
    def test_common_geojson_preserves_every_usage_cell(self):
        d=document();g,n,m,_,_=convert(R,d['profile'],Rule(d['profile']),d['texts'],'2030-01-02',native=d['native'])
        e=next(f for f in g['features'] if f['properties']['sog']=='airway');self.assertEqual((n,m),(2,1));usage=e['properties']['publishedUsage']
        self.assertTrue(usage['requiresReview']);self.assertIn('prior written clearance',usage['document']);self.assertIn('Published access note',usage['route']);self.assertIn('Forwards Odd',str(usage['segmentCells']));self.assertNotIn('levelDirections',e['properties']);json.dumps(g,allow_nan=False)
    def test_missing_or_unqualified_datum_refuses(self):
        for fields in ({},{'coordinateDatum':'WGS84'},{'coordinateDatum':'ED50','datumReference':'GEN 2.1, invented'}):
            d=document();d['profile']['layout'].pop('coordinateDatum');d['profile']['layout'].pop('datumReference');d['profile']['layout'].update(fields)
            with self.assertRaises(Refusal):read(d)
    def test_cross_page_leg_keeps_origin_and_end(self):
        d=document(route_pages=2,blank=True);v=read(d);self.assertEqual(len(v['segments']),2);e=v['segments'][1];self.assertEqual((e['page'],e['publishedUsage']['startPage'],e['publishedUsage']['endPage']),(3,2,3));self.assertEqual((e['a']['id'],e['b']['id']),('Z00001','Z00002'))
    def test_unread_middle_point_is_not_bridged(self):
        d=document(legs_per_route=3);change(d,2,7,2,'45 99 00.0 N 010 00 00.0 E');v=read(d);self.assertEqual(len(v['segments']),1);self.assertEqual(v['segments'][0]['a']['id'],'Z00002');self.assertEqual(v['stats']['unjoined'],2)
    def test_distance_missing_zero_or_wrong_never_computed(self):
        for value in ('','0 NM','NaN NM','9.0 NM','1.0 KM'):
            d=document();change(d,2,6,3,value);v=read(d);self.assertEqual(v['segments'],[]);self.assertGreater(v['stats']['unjoined'],0)
    def test_direction_cells_do_not_supply_assumed_reverse_or_parity(self):
        for value,expected in [('',None),('Forwards Odd','F'),('Odd','F'),('ATC ONLY',None)]:
            d=document();change(d,2,6,6,value);v=read(d);self.assertEqual(v['segments'][0]['dir'],expected);self.assertNotIn('levelDirections',v['segments'][0])
    def test_unknown_row_or_physical_cell_refuses(self):
        for row,col,value in [(5,0,'X'),(6,4,None),(6,2,None),(2,3,'DIST KM')]:
            d=document();change(d,2,row,col,value)
            with self.assertRaises(Refusal):read(d)
    def test_conflicting_positions_remove_all_incident_legs(self):
        d=document(routes=2);change(d,3,5,2,'45 00 30.0 N 010 00 00.0 E');v=read(d);self.assertEqual(v['stats']['conflicting_points'],1);self.assertEqual(v['segments'],[])
    def test_index_missing_reordered_or_wrong_route_refuses(self):
        for row,col,value in [(1,0,'X800'),(1,1,'ENR 3.3 - 3')]:
            d=document();change(d,1,row,col,value)
            with self.assertRaises(Refusal):read(d)
        d=document();change(d,2,4,0,'Z801')
        with self.assertRaises(Refusal):read(d)
    def test_complete_native_sequence_required(self):
        for f in (lambda d:d['native'].pop(),lambda d:d['native'][1].update(page=99),lambda d:d['native'][1].update(extra='x')):
            d=document();f(d)
            with self.assertRaises(Refusal):read(d)
    def test_owner_amendment_and_scope_required(self):
        for a,b in [('AIP MODELSTATE','AIP OTHERSTATE'),('AIRAC AMDT 001 2030','unread amendment'),('1. Low Flight Network (LFN) ATS Routes','Ordinary routes')]:
            d=document();d['texts'][0]=d['texts'][0].replace(a,b)
            with self.assertRaises(Refusal):read(d)
    def test_exact_output_limit_and_one_under(self):
        d=document();v=read(d);size=len(R.dump({'points':v['points'],'segments':[],'extra':v['extra'],'stats':v['stats']}))+sum(R.segment_size(e)+bool(i) for i,e in enumerate(v['segments']))
        with patch.object(R,'MAX_OUTPUT_CHARS',size):self.assertEqual(read(d),v)
        with patch.object(R,'MAX_OUTPUT_CHARS',size-1):
            with self.assertRaises(Refusal):read(d)
    def test_exact_route_count_and_one_over(self):
        start=time.monotonic();self.assertEqual(len(read(document(routes=128))['segments']),128);self.assertLess(time.monotonic()-start,5)
        with self.assertRaises(Refusal):read(document(routes=129))
    def test_printed_datum_and_profile_conflict(self):
        d=document();d['texts'][0]=d['texts'][0].replace('ENR 3.3 OTHER ROUTES','ENR 3.3 OTHER ROUTES\nDatum ED50')
        with self.assertRaises(Refusal):read(d)
        d['texts'][0]=d['texts'][0].replace('Datum ED50','Datum WGS84');d['profile']['layout'].pop('coordinateDatum');d['profile']['layout'].pop('datumReference');self.assertEqual(len(read(d)['segments']),1)
    def test_unbound_native_values_refuse(self):
        d=document();d['native'][1]['tables'][0]['rows'][5][2]='46 00 00.0 N 010 00 00.0 E'
        with self.assertRaises(Refusal):read(d)
    def test_exact_4096_legs_and_one_more(self):
        d=document(route_pages=128,legs_per_route=32,alternating=True);start=time.monotonic();self.assertEqual(len(read(d)['segments']),4096);self.assertLess(time.monotonic()-start,8)
        d=document(route_pages=129,legs_per_route=32,alternating=True)
        with self.assertRaisesRegex(Refusal,'leg count bound'):read(d)
    def test_actual_8192_points_then_8193_refuses(self):
        def many(n):
            d=document(route_pages=3);left=n-4;serial=0
            for page in d['native'][1:]:
                table=page['tables'][0];rows=copy.deepcopy(table['rows']);spans=[]
                for r,bs in enumerate(table['boxes']):
                    for c,b in enumerate(bs):
                        if b is None:continue
                        w=round((b[2]-b[0])/60);h=round((b[3]-b[1])/16)
                        if w>1 or h>1:spans.append((r,c,h,w))
                for _ in range(min(left,2800)):
                    p=point(serial%2,alternating=True);p[1]='X'+str(serial).zfill(5);serial+=1;left-=1;at=len(rows);rows.append(p);spans.extend([(at,2,1,4),(at,6,1,3)]);d['texts'][page['page']-1]=d['texts'][page['page']-1].replace('AIRAC AMDT',p[1]+'\n'+p[2]+'\nAIRAC AMDT')
                page['tables']=[ruled(rows,spans)]
            self.assertEqual(left,0);return d
        self.assertEqual(len(read(many(8192))['points']),8192)
        with self.assertRaisesRegex(Refusal,'point count bound'):read(many(8193))
    def test_actual_8million_text_budget_and_one_more(self):
        d=document(route_pages=198,blank=True);left=8000000-sum(map(len,d['texts']))
        for i in range(len(d['texts'])):
            take=min(left,190000-len(d['texts'][i]));left-=take;chunks=['\n'] if take else []
            if take:take-=1
            while take:
                n=min(400,take);chunks.append(' '*(n-1)+'\n');take-=n
            d['texts'][i]+=''.join(chunks)
        self.assertEqual(left,0);self.assertEqual(sum(map(len,d['texts'])),8000000);self.assertEqual(len(read(d)['segments']),198);d['texts'][-1]+=' '
        with self.assertRaises(Refusal):read(d)
    def test_exact_200_pages_and_one_more(self):
        d=document(route_pages=198,blank=True);self.assertEqual(len(d['texts']),200);start=time.monotonic();self.assertEqual(len(read(d)['segments']),198);self.assertLess(time.monotonic()-start,5)
        d['texts'].append(d['texts'][-1]);d['native'].append(copy.deepcopy(d['native'][-1]))
        with self.assertRaises(Refusal):read(d)
    def test_unexpected_blank_or_removed_route_table_refuses(self):
        d=document(route_pages=2);d['native'][1]['tables']=[]
        with self.assertRaises(Refusal):read(d)
    def test_blank_with_extra_operational_text_is_not_ignored(self):
        d=document(blank=True);d['texts'][-1]+='\nUse subject to additional clearance'
        with self.assertRaises(Refusal):read(d)
    def test_exact_text_bound_then_one_more(self):
        d=document();d['texts'][1]+='\n'+' '*100;size=sum(map(len,d['texts']))
        with patch.object(R,'MAX_TEXT_CHARS',size):self.assertEqual(len(read(d)['segments']),1)
        with patch.object(R,'MAX_TEXT_CHARS',size-1):
            with self.assertRaises(Refusal):read(d)
if __name__=='__main__':unittest.main()
