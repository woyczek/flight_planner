"""Invented collated RNAV/NIL layouts; no runner or original-source fixtures."""
import copy,json,sys,time,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'tools'))
from aip.readers import table_sections as R
from aip import pdf_tables as B,common,sets

def data(style='compact'):return json.loads((ROOT/'tests/fixtures/aip_table_sections'/(style+'.json')).read_text(encoding='utf-8'))
def read(d):return R.read(d['texts'],d['profile'],native=d['native'])
def blank(style,part='3.1'):
    if style=='symbol':return 'ENR '+part+' - 2\nAIRAC effective date 01 JAN 2026 AIP - XLAND\n(A01/26) Model AIS - Test'
    return '01 JAN 2026\nTHIS PAGE INTENTIONALLY LEFT BLANK\nENR '+part+' - 2 AIP XLAND\nModel AIS, CH-0000 INVENTEDREISSUE AMDT 001 2026\n01 JAN 2026\n01 JA N 2026'
def add_second_nil(d):
    p=d['texts'][0].replace('3.1','3.3').replace('ROTTE CONVENZIONALI','ALTRE ROTTE').replace('CONVENTIONAL NAVIGATION ROUTES','OTHER ROUTES');d['profile']['layout']['nilParts'].append('3.3');d['texts'].append(p)

class TableSections(unittest.TestCase):
    def test_exact_pure_shape_and_common_conversion_all_styles(self):
        for style in R._STYLES:
            d=data(style);before=copy.deepcopy(d);v=read(d);self.assertEqual(d,before);self.assertEqual(set(v),{'points','segments','extra','stats'});self.assertEqual(len(v['segments']),1);g,np,ns,info,dates=common.convert(R,d['profile'],sets.Rule(d['profile']),d['texts'],'2026-12-01',native=d['native']);self.assertEqual((np,ns),(2,1));self.assertEqual(g['features'][0]['geometry']['coordinates'],[10,45]);self.assertEqual(g['routeSections'][0]['state'],'published-NIL');self.assertEqual(info['pages'],2)
    def test_inherited_numeric_and_direction_facts_unchanged(self):
        for style in R._STYLES:
            d=data(style);n=copy.deepcopy(d['native']);n[0]['page']=1;a=B.read(d['texts'][1:],d['profile'],style,600,n)['segments'][0];b=read(d)['segments'][0]
            for k in ('a','b','nm','trk','lower','upper','dir','levelDirections','directionFloors','directionBands'):self.assertEqual(a[k],b[k])
    def test_global_page_and_evidence_are_remapped(self):
        for style in R._STYLES:
            d=data(style);s=read(d)['segments'][0];self.assertEqual(s['page'],2);self.assertEqual(s['directionEvidence']['page'],2);self.assertTrue(all(c['page']==2 for c in s['directionEvidence']['columns']))
    def test_missing_native_does_not_grant_reciprocal_permission(self):
        for style in R._STYLES:
            d=data(style);d['native']=None;v=read(d);self.assertIsNone(v['segments'][0]['dir']);self.assertEqual(v['stats']['direction_unknown'],1)
    def test_no_source_id_dispatch(self):
        d=data();d['profile']['id']='different';self.assertEqual(read(d),read(data()))
    def test_two_nil_parts_in_symbol_layout(self):
        d=data('symbol');add_second_nil(d);v=R.identify(d['texts'],d['profile']);self.assertEqual([x['part'] for x in v['routeSections']],['3.1','3.3']);self.assertEqual(read(d)['stats']['nil_sections'],2)
    def test_final_blank_pages_are_explicit_or_layout_defined(self):
        for style in ('symbol','spaced'):
            d=data(style);d['texts'].append(blank(style));self.assertEqual(read(d)['stats']['nil_pages'],2);self.assertEqual(R.identify(d['texts'],d['profile'])['routeSections'][0]['pages'],2)
    def test_blank_with_data_is_not_discarded(self):
        for style in ('symbol','spaced'):
            d=data(style);d['texts'].append(blank(style)+'\nA1 450000N 0100000E')
            with self.assertRaises(common.Refusal):read(d)
    def test_blank_not_an_independent_nil_proof(self):
        d=data('symbol');d['texts'][0]=blank('symbol').replace(' - 2',' - 1')
        with self.assertRaises(common.Refusal):read(d)
    def test_compact_has_no_implicit_blank(self):
        d=data();d['texts'].append(d['texts'][0].replace(' - 1',' - 2').replace('NIL',''))
        with self.assertRaises(common.Refusal):read(d)
    def test_nil_followed_by_fra_prose_is_refused(self):
        for style in R._STYLES:
            d=data(style);d['texts'][0]+='\nFRA connecting routes require equipment'
            with self.assertRaises(common.Refusal) as c:read(d)
            self.assertEqual(c.exception.reason,'not-routes')
    def test_whole_nil_must_be_printed(self):
        for style in R._STYLES:
            d=data(style);d['texts'][0]=d['texts'][0].replace('NIL','UNKNOWN')
            with self.assertRaises(common.Refusal):read(d)
    def test_missing_or_unexpected_section_refuses(self):
        for mutate in [lambda d:d['texts'].pop(0),lambda d:d['texts'].append(d['texts'][0].replace('3.1','3.3'))]:
            d=data();mutate(d)
            with self.assertRaises(common.Refusal):read(d)
    def test_country_and_publisher_must_match_exactly(self):
        for style in R._STYLES:
            for old,new in [('XLAND','XLANDMORE'),('Model AIS','Other AIS')]:
                d=data(style);d['texts'][0]=d['texts'][0].replace(old,new)
                with self.assertRaises(common.Refusal):read(d)
    def test_missing_or_invalid_amendment_refuses(self):
        for style,old in [('compact','AIRAC AMDT 01/26'),('symbol','(A01/26)'),('spaced','REISSUE AMDT 001 2026')]:
            d=data(style);d['texts'][0]=d['texts'][0].replace(old,'unknown amendment')
            with self.assertRaises(common.Refusal):read(d)
    def test_bad_section_sequence_and_duplicate_heading_refuse(self):
        for style in R._STYLES:
            for mutate in [lambda s:s.replace('3.1 - 1','3.1 - 2'),lambda s:'ENR 3.1 - 1\n'+s]:
                d=data(style);d['texts'][0]=mutate(d['texts'][0])
                with self.assertRaises(common.Refusal):read(d)
    def test_bad_profile_values_use_closed_refusal(self):
        for profile in [None,{}, {'layout':{}}, {'layout':{'tableStyle':[]}}, {'layout':{'tableStyle':'symbol','nilParts':[['3.1']],'parts':['3.2']}}]:
            with self.assertRaises(common.Refusal):R.read(data()['texts'],profile)
    def test_missing_printed_distance_not_replaced_by_geometry(self):
        d=data();d['texts'][1]=d['texts'][1].replace('1.0','15.0');self.assertEqual(read(d)['segments'],[])
    def test_no_bridge_past_bad_coordinate(self):
        d=data();d['texts'][1]=d['texts'][1].replace('450100N','950100N');self.assertEqual(read(d)['segments'],[])
    def test_native_duplicate_foreign_and_unbounded_numbers_refuse(self):
        for mutation in [lambda n:n.append(copy.deepcopy(n[0])),lambda n:n[0].update(page=3),lambda n:n[0].update(width=10**400),lambda n:n[0]['words'][0].update(x0=10**400)]:
            d=data();mutation(d['native'])
            with self.assertRaises(common.Refusal):read(d)
    def test_metadata_exact_serialized_limit(self):
        d=data();v=R.identify(d['texts'],d['profile']);n=len(R.dump(v))
        with patch.object(R,'MAX_META_CHARS',n):self.assertEqual(R.identify(d['texts'],d['profile']),v)
        with patch.object(R,'MAX_META_CHARS',n-1):
            with self.assertRaises(common.Refusal):R.identify(d['texts'],d['profile'])
    def test_reading_exact_serialized_limit(self):
        for style in R._STYLES:
            d=data(style);v=read(d);n=len(R.dump(v))
            with patch.object(R,'MAX_OUTPUT_CHARS',n):self.assertEqual(read(d),v)
            with patch.object(R,'MAX_OUTPUT_CHARS',n-1):
                with self.assertRaises(common.Refusal):read(d)
    def test_native_actual_serialized_limit(self):
        d=data();n=R.MAX_NATIVE_CHARS-len(R.dump(d['native']))-len(',"pad":""');d['native'][0]['pad']='x'*n;self.assertEqual(len(R.dump(d['native'])),R.MAX_NATIVE_CHARS);self.assertEqual(read(d)['stats']['direction_read'],1);d['native'][0]['pad']+='x'
        with self.assertRaises(common.Refusal):read(d)
    def test_actual_per_page_text_bound(self):
        d=data();t=d['texts'][0];n=200000-len(t);d['texts'][0]=t+' \n'*(n//2)+' '*(n%2);self.assertTrue(read(d)['segments']);d['texts'][0]+=' '
        with self.assertRaises(common.Refusal):read(d)
    def test_line_bound_is_not_silently_discarded(self):
        d=data();d['texts'][0]+='\n'+'x'*401
        with self.assertRaises(common.Refusal):read(d)
    def test_actual_route_count_limit_for_each_style(self):
        for style,count in R._ROUTE_PAGES.items():
            d=data(style);route=d['texts'][1];d['texts']=[d['texts'][0]]+[route if style=='symbol' else route.replace(' - 1',' - '+str(i)) for i in range(1,count+1)];d['native']=None;self.assertEqual(len(read(d)['segments']),count);d['texts'].append(route)
            with self.assertRaises(common.Refusal):read(d)
    def test_actual_overall_text_limit(self):
        d=data('symbol');t=d['texts'][1];n=200000-len(t);big=t+' \n'*(n//2)+' '*(n%2);d['texts']=[d['texts'][0]]+[big]*59;left=R.MAX_CHARS-sum(map(len,d['texts']));d['texts'].append(t+' \n'*((left-len(t))//2)+' '*((left-len(t))%2));d['native']=None;self.assertEqual(sum(map(len,d['texts'])),R.MAX_CHARS);self.assertTrue(read(d)['segments']);d['texts'][-1]+=' '
        with self.assertRaises(common.Refusal):read(d)
    def test_latest_date_uses_nil_evidence_too(self):
        d=data();d['texts'][0]=d['texts'][0].replace('01 JAN 26','01 DEC 26').replace('01/26','09/26');self.assertEqual(R.identify(d['texts'],d['profile'])['latest'],{'date':'2026-12-01','amdt':'009/2026'})

    def test_explicit_forward_backward_and_reciprocal_native_cells(self):
        for style in R._STYLES:
            for flow in ('F','B','FB'):
                d=data(style);d['native'][0]['words']=[w for w in d['native'][0]['words'] if w['top']!=250 or 'F' in flow and w['x0']<315 or 'B' in flow and w['x0']>315];self.assertEqual(read(d)['segments'][0]['dir'],flow)
    def test_contiguous_symbol_continuation_keeps_global_end_page(self):
        d=data('symbol');text=d['texts'][1];before,after=text.split('\u25b2 FGHIJ');header=text.split('1 2 3 4 5 6')[0].replace('Z801 - 1','Z801 - 2');d['texts']=[d['texts'][0],before,header+'1 2 3 4 5 6\n\u25b2 FGHIJ'+after];d['native']=None;s=read(d)['segments'][0];self.assertEqual((s['page'],s['_endPage']),(2,3))
    def test_nil_does_not_bridge_symbol_route_continuation(self):
        d=data('symbol');text=d['texts'][1];before,after=text.split('\u25b2 FGHIJ');header=text.split('1 2 3 4 5 6')[0].replace('Z801 - 1','Z801 - 2');d['texts']=[before,d['texts'][0],header+'1 2 3 4 5 6\n\u25b2 FGHIJ'+after];d['native']=None
        with self.assertRaises(common.Refusal):read(d)
    def test_actual_collated_page_limit_and_one_over(self):
        d=data('symbol');add_second_nil(d);d['texts']=[d['texts'][0],blank('symbol')]+[d['texts'][1]]*600+[d['texts'][-1],blank('symbol','3.3')];d['native']=None;self.assertEqual(len(d['texts']),R.MAX_PAGES);self.assertEqual(len(read(d)['segments']),600);d['texts'].append(d['texts'][-1])
        with self.assertRaises(common.Refusal):read(d)
    def test_metadata_latest_amendment_numeric_tie(self):
        d=data();d['texts'][0]=d['texts'][0].replace('01 JAN 26','12 NOV 26').replace('01/26','09/26');self.assertEqual(R.identify(d['texts'],d['profile'])['latest'],{'date':'2026-11-12','amdt':'009/2026'})
    def test_empty_input_and_invalid_native_json_use_closed_refusal(self):
        for texts in [[],None,[None],{}]:
            with self.assertRaises(common.Refusal):R.read(texts,data()['profile'])
        for native in [True,[None],[{'page':1,'width':float('nan')}]]:
            d=data();d['native']=native
            with self.assertRaises(common.Refusal):read(d)

    def test_conflicting_supplement_amendments_are_not_silently_removed(self):
        d=data();d['texts'][0]+='\nAIRAC AMDT 02/26'
        with self.assertRaises(common.Refusal) as c:read(d)
        self.assertEqual(c.exception.reason,'no-amendment')
    def test_compact_and_spaced_do_not_invent_a_nil_shape_for_33(self):
        for style in ('compact','spaced'):
            d=data(style);d['profile']['layout']['nilParts']=['3.3'];d['texts'][0]=d['texts'][0].replace('3.1','3.3')
            with self.assertRaises(common.Refusal):read(d)

    def test_another_owner_changes_only_printed_ownership_and_profile(self):
        for style in R._STYLES:
            d=data(style);before=read(d);d['profile'].update(country='YLAND',publisher='Other AIS',id='otherais');d['texts']=[t.replace('XLAND','YLAND').replace('Model AIS','Other AIS').replace('MODEL AIS','Other AIS') for t in d['texts']];self.assertEqual(read(d),before)

if __name__=='__main__':unittest.main()
