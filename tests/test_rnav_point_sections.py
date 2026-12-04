"""Invented whole-document RNAV/NIL/points composition, including contradictions."""
import copy,json,sys,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'tools'))
from aip.readers import rnav_point_sections as R
from aip import common,sets,point_context
F=ROOT/'tests/fixtures/aip_rnav_points'
def data(style='compact'):return json.loads((F/(style+'.json')).read_text(encoding='utf-8'))
def read(d):return R.read(d['texts'],d['profile'],native=d['native'])
def other_route(d):
    r=d['texts'][1].replace('ENR 3.2 - 1','ENR 3.2 - 2').replace('Z801','Z802').replace('ABCDE','UVWXY').replace('FGHIJ','MNOPQ').replace('450000N','450200N').replace('450100N','450300N');d['texts'].insert(2,r);d['native']=None

class WholeSourcePoints(unittest.TestCase):
    def test_exact_pure_shape_and_common_conversion_both_layouts(self):
        for style in ('compact','marked'):
            d=data(style);before=copy.deepcopy(d);v=read(d);self.assertEqual(d,before);self.assertEqual(set(v),{'points','segments','extra','stats'});g,np,ns,info,dates=common.convert(R,d['profile'],sets.Rule(d['profile']),d['texts'],'2030-01-03',native=d['native']);self.assertEqual((np,ns),(3,1));self.assertEqual(g['features'][0]['geometry']['coordinates'],[10,45]);self.assertEqual(info['routeSections'][0]['state'],'published-NIL');self.assertEqual(v['segments'][0]['dir'],'FB');self.assertTrue(all(type(v) is int for v in v['stats'].values()))
    def test_complete_point_list_adds_isolated_points_without_dct_edges(self):
        d=data();v=read(d);self.assertEqual({p['id'] for p in v['points']},{'ABCDE','FGHIJ','KLMNO'});self.assertEqual([(s['a']['id'],s['b']['id']) for s in v['segments']],[('ABCDE','FGHIJ')]);self.assertTrue(all('fraRelevance' not in p for p in v['points']))
    def test_identical_source_coordinates_share_common_six_decimal_precision(self):
        v=read(data());p=next(p for p in v['points'] if p['id']=='FGHIJ');self.assertEqual(p['lat'],45.016667);self.assertEqual(v['stats']['cross_document_conflicts'],0)
    def test_cross_document_conflict_drops_all_incident_edges(self):
        for style in ('compact','marked'):
            d=data(style)
            if style=='compact':d['texts'][2]=d['texts'][2].replace('ABCDE 450000N','ABCDE 450030N')
            else:d['texts'][2]=d['texts'][2].replace('ABCDE 45 00 00.0 0N','ABCDE 45 00 30.0 0N')
            v=read(d);self.assertNotIn('ABCDE',{p['id'] for p in v['points']});self.assertEqual(v['segments'],[]);self.assertEqual((v['stats']['cross_document_conflicts'],v['stats']['conflict_segments']),(1,1))
    def test_cross_document_conflict_preserves_unrelated_route(self):
        d=data();other_route(d);d['texts'][3]=d['texts'][3].replace('ABCDE 450000N','ABCDE 450030N');v=read(d);self.assertEqual([s['route'] for s in v['segments']],['Z802']);self.assertEqual(v['stats']['conflict_segments'],1)
    def test_inherited_route_conflict_cannot_be_filled_from_designated_list(self):
        d=data();other_route(d);d['texts'][2]=d['texts'][2].replace('UVWXY','ABCDE')
        v=read(d);self.assertNotIn('ABCDE',{p['id'] for p in v['points']});self.assertEqual(v['segments'],[]);self.assertEqual(v['stats']['inherited_point_conflicts'],1)
    def test_unknown_datum_is_not_filled_by_a_route_endpoint(self):
        for style in ('compact','marked'):
            d=data(style);d['profile']['layout'].pop('coordinateDatum');d['profile']['layout'].pop('datumReference')
            with self.assertRaises(common.Refusal):read(d)
    def test_same_coordinates_with_different_identifiers_are_not_joined(self):
        d=data();d['texts'][3]=d['texts'][3].replace('450200N','450100N');v=read(d);self.assertEqual(len(v['points']),3);self.assertEqual(len(v['segments']),1);self.assertEqual(v['segments'][0]['b']['id'],'FGHIJ')
    def test_point_source_remark_replaces_empty_route_remark(self):
        v=read(data());p=next(p for p in v['points'] if p['id']=='ABCDE');self.assertIn('Only available',p['remarks']);self.assertEqual(p['page'],3)
    def test_reordered_documents_remap_native_and_point_provenance(self):
        for style in ('compact','marked'):
            d=data(style);d['texts']=d['texts'][2:]+d['texts'][:2];d['native'][0]['page']=4;v=read(d);s=v['segments'][0];self.assertEqual(s['page'],4);self.assertEqual(s['directionEvidence']['page'],4);self.assertEqual(next(p['page'] for p in v['points'] if p['id']=='ABCDE'),1);info=R.identify(d['texts'],d['profile']);self.assertEqual([a['page'] for a in info['amendments']],[1,2,3,4])
    def test_contiguous_marked_cross_page_leg_keeps_global_pages(self):
        d=data('marked');r=d['texts'][1];first=r[:r.index('# FGHIJ')]+r[r.index('ENR 3.2 -'):];second='AIP XLAND\nMODEL AIS\n# FGHIJ\n45 01 00.00N 010 00 00.00E\nENR 3.2 - Z810 - 2\n12 NOV 2026\nAMDT 005';d['texts']=[d['texts'][0],first,second]+d['texts'][2:];d['native']=None;v=read(d);self.assertEqual((v['segments'][0]['page'],v['segments'][0]['_endPage']),(2,3))
    def test_point_document_interrupts_a_route_continuation(self):
        d=data('marked');r=d['texts'][1];first=r[:r.index('# FGHIJ')]+r[r.index('ENR 3.2 -'):];second='AIP XLAND\nMODEL AIS\n# FGHIJ\n45 01 00.00N 010 00 00.00E\nENR 3.2 - Z810 - 2\n12 NOV 2026\nAMDT 005';d['texts']=[d['texts'][0],first]+d['texts'][2:]+[second];d['native']=None
        with self.assertRaises(common.Refusal):read(d)
    def test_missing_native_does_not_infer_flow(self):
        d=data();d['native']=None;self.assertIsNone(read(d)['segments'][0]['dir'])
    def test_missing_or_unexpected_original_refuses(self):
        for texts in [data()['texts'][:2],data()['texts'][2:],data()['texts']+['AIP XLAND\nENR 2.1 - 1']]:
            d=data();d['texts']=texts
            with self.assertRaises(common.Refusal):read(d)
    def test_foreign_or_duplicate_native_evidence_refuses(self):
        for mutation in [lambda n:n[0].update(page=5),lambda n:n.append(copy.deepcopy(n[0])),lambda n:n[0].update(width=10**400)]:
            d=data();mutation(d['native'])
            with self.assertRaises(common.Refusal):read(d)
    def test_wrong_profile_style_and_input_types_refuse_closed(self):
        for profile in [None,{}, {'layout':{}}, {'layout':{'routeStyle':[]}}]:
            with self.assertRaises(common.Refusal):R.read(data()['texts'],profile)
        for texts in [None,[],[None],{}]:
            with self.assertRaises(common.Refusal):R.read(texts,data()['profile'])
    def test_exact_reading_serialized_bound_including_conflict_counter_growth(self):
        for conflict in (False,True):
            d=data();other_route(d)
            if conflict:d['texts'][3]=d['texts'][3].replace('ABCDE 450000N','ABCDE 450030N')
            v=read(d);n=len(R.dump(v))
            with patch.object(R,'MAX_OUTPUT_CHARS',n):self.assertEqual(read(d),v)
            with patch.object(R,'MAX_OUTPUT_CHARS',n-1):
                with self.assertRaises(common.Refusal):read(d)
    def test_exact_identity_serialized_bound(self):
        d=data();v=R.identify(d['texts'],d['profile']);n=len(R.dump(v))
        with patch.object(R,'MAX_META_CHARS',n):self.assertEqual(R.identify(d['texts'],d['profile']),v)
        with patch.object(R,'MAX_META_CHARS',n-1):
            with self.assertRaises(common.Refusal):R.identify(d['texts'],d['profile'])
    def test_total_text_bound(self):
        d=data();n=sum(map(len,d['texts']))
        with patch.object(R,'MAX_CHARS',n):self.assertEqual(len(read(d)['points']),3)
        with patch.object(R,'MAX_CHARS',n-1):
            with self.assertRaises(common.Refusal):read(d)
    def test_per_page_bound_and_one_over(self):
        d=data();t=d['texts'][0];n=200000-len(t);d['texts'][0]=t+' \n'*(n//2)+' '*(n%2);self.assertEqual(len(read(d)['points']),3);d['texts'][0]+=' '
        with self.assertRaises(common.Refusal):read(d)
    def test_actual_collated_page_bound_and_one_over(self):
        d=data('marked');nil=d['texts'][0];route=d['texts'][1];a,b=d['texts'][2:];prefix=a[:a.index('ABCDE')];footer=a[a.index('ENR 4.4-1'):];pointpages=[prefix+'AAAAA 45 00 00.00N 010 00 00.00E\n'+footer]
        for i in range(2,201):
            ident='ZZ'+chr(65+i//676)+chr(65+i//26%26)+chr(65+i%26);pointpages.append(b.replace('KLMNO',ident).replace('ENR 4.4-2','ENR 4.4-'+str(i)))
        d['texts']=[nil.replace('ENR 3.1-1','ENR 3.1-'+str(i)) for i in range(1,21)]+[route.replace('Z810','Z'+str(800+i)) for i in range(200)]+pointpages;d['native']=None;self.assertEqual(len(d['texts']),R.MAX_PAGES);self.assertEqual(len(read(d)['segments']),200);d['texts'].append(pointpages[-1])
        with self.assertRaises(common.Refusal):read(d)
    def test_common_bounds_are_checked_before_coordinate_rounding(self):
        with self.assertRaises(common.Refusal):point_context.position('450000.001N','0100000E',[45,45.0000001,0,20])
    def test_vfr_page_debt_survives_composition(self):
        d=data();p=ROOT/'tests/fixtures/aip_point_completion/vfr-subsection.json';d['texts'].append(json.loads(p.read_text(encoding='utf-8'))['text']);v=read(d);self.assertEqual(v['stats']['point_unread_vfr_pages'],1);self.assertEqual(len(v['segments']),1)
    def test_source_id_never_selects_the_reader(self):
        d=data();d['profile']['id']='not-a-country';self.assertEqual(read(d),read(data()))

    def test_published_unlimited_survives_whole_document_conversion(self):
        import math
        for style in ('compact','marked'):
            d=data(style);d['texts'][1]=d['texts'][1].replace('FL 200','UNL').replace('FL200','UNL');v=read(d);self.assertEqual(v['segments'][0]['upper'],math.inf);g,np,ns,info,dates=common.convert(R,d['profile'],sets.Rule(d['profile']),d['texts'],'2030-01-03',native=d['native']);self.assertEqual(next(f for f in g['features'] if f['properties'].get('sog')=='airway')['properties']['upper'],'UNL');json.dumps(g,allow_nan=False)

if __name__=='__main__':unittest.main()
