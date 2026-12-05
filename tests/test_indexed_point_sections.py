"""Invented composed RNAV/point collections: permission preservation and conflicts."""
import copy,json,sys,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'tools'),str(ROOT/'tests')]
from aip.readers import indexed_point_sections as R,interleaved_rnav,split_rnav
from aip.common import Refusal,convert
from aip.sets import Rule
from aip_fact_encoding import encoded
from aip.reading_json import segment_size
from indexed_points_fixtures import data,I,S
from designator_fixtures import page


def read(d):return R.read(d['texts'],d['profile'],native=d['native'])


def collection(count):
    d=data('split');point=d['texts'][-1];d['texts']=[];d['native']=[]
    for i in range(1,count+1):
        route='Z'+str(i);d['texts'].append(S.split(route=route,day='06 JUN 2030',amdt='017/2030'));n=S.native();n[0]['page']=i
        for w in n[0]['words']:
            if w['text']=='Z810':w['text']=route
        d['native']+=n
    d['texts'].append(point);return d


class IndexedPoints(unittest.TestCase):
    def test_exact_shape_purity_and_positions_both_families(self):
        for style in ['interleaved','split']:
            d=data(style);before=copy.deepcopy(d);v=read(d);self.assertEqual(d,before);self.assertEqual(set(v),{'points','segments','extra','stats'});self.assertEqual({p['id'] for p in v['points']},{'ABCDE','FGHIJ','KLMNO'});self.assertEqual(len(v['segments']),1);self.assertTrue(all(type(x) is int for x in v['stats'].values()))
    def test_inherited_directions_levels_and_printed_distance_are_unchanged(self):
        for style,base in [('interleaved',interleaved_rnav),('split',split_rnav)]:
            for flow in ['F','B','FB']:
                d=data(style,flow=flow);expected=base.read(d['texts'][:1],d['profile'],native=d['native']);got=read(d);self.assertEqual(got['segments'],expected['segments']);self.assertEqual(got['extra'],list(expected['extra']))
    def test_points_first_remaps_every_provenance_field(self):
        for style in ['interleaved','split']:
            d=data(style,first=True);s=read(d)['segments'][0];self.assertEqual(s['page'],2);self.assertEqual(s['directionEvidence']['page'],2);self.assertEqual([x['page'] for x in R.identify(d['texts'],d['profile'])['amendments']],[1,2])
    def test_common_conversion_both_styles_has_only_one_real_leg(self):
        for style in ['interleaved','split']:
            d=data(style);g,np,ns,info,dates=convert(R,d['profile'],Rule(d['profile']),d['texts'],'2030-06-07',native=d['native']);self.assertEqual((np,ns),(3,1));self.assertEqual(sum(f['properties'].get('sog')=='airway' for f in g['features']),1)
    def test_unknown_direction_stays_unknown_through_common_conversion(self):
        d=data();d['native']=None;self.assertIsNone(read(d)['segments'][0]['dir'])
        g,*_=convert(R,d['profile'],Rule(d['profile']),d['texts'],'2030-06-07');self.assertEqual(read(d)['stats']['route_direction_unknown'],1);self.assertTrue(all(f['properties'].get('dir') is None for f in g['features'] if f['properties'].get('sog')=='airway'))
    def test_isolated_points_never_make_a_dct_edge(self):
        v=read(data());self.assertEqual([(s['a']['id'],s['b']['id']) for s in v['segments']],[('ABCDE','FGHIJ')]);self.assertIn('model contextual note',next(p for p in v['points'] if p['id']=='KLMNO')['remarks'])
    def test_cross_document_conflict_drops_point_and_incident_leg(self):
        d=data();d['texts'][-1]=d['texts'][-1].replace('ABCDE 450000N','ABCDE 450030N');v=read(d);self.assertEqual(v['segments'],[]);self.assertNotIn('ABCDE',{p['id'] for p in v['points']});self.assertEqual(v['stats']['cross_document_conflicts'],1);self.assertEqual(v['stats']['conflict_segments'],1)
    def test_inherited_point_conflict_cannot_be_repaired_by_route_positions(self):
        d=data();d['texts'][-1]=d['texts'][-1].replace('FGHIJ 450100N','ABCDE 450100N')
        with self.assertRaises(Refusal):read(d)
    def test_missing_datum_cannot_reuse_positions_from_the_airway(self):
        d=data();d['profile']['layout'].pop('coordinateDatum');d['profile']['layout'].pop('datumReference')
        with self.assertRaises(Refusal):read(d)
    def test_split_collection_restarts_its_local_page_numbers(self):
        d=collection(2);v=read(d);self.assertEqual(v['stats']['route_documents'],2);self.assertEqual([s['page'] for s in v['segments']],[1,2]);self.assertEqual({s['route'] for s in v['segments']},{'Z1','Z2'})
    def test_split_duplicate_route_document_or_missing_start_refuses(self):
        for bad in ['ENR 3.2 Z1 - 1','ENR 3.2 Z2 - 2']:
            d=collection(2);d['texts'][1]=d['texts'][1].replace('ENR 3.2 Z2 - 1',bad)
            with self.assertRaises(Refusal):read(d)
    def test_cross_collection_conflict_filters_all_routes(self):
        d=collection(2);d['texts'][1]=d['texts'][1].replace('450000N','450010N');v=read(d);self.assertEqual(v['segments'],[]);self.assertEqual(v['stats']['conflict_segments'],2)
    def test_actual_120_documents_and_121(self):
        d=collection(120);self.assertEqual(len(read(d)['segments']),120)
        with self.assertRaises(Refusal):read(collection(121))
    def test_native_pages_are_bound_to_the_global_collection(self):
        d=data();d['native'][0]['page']=3
        with self.assertRaises(Refusal):read(d)
    def test_oversized_or_nonfinite_native_values_refuse(self):
        for value in [float('nan'),10**400]:
            d=data();d['native'][0]['width']=value
            with self.assertRaises(Refusal):read(d)
    def test_bad_types_styles_missing_parts_and_interrupted_sources_refuse(self):
        d=data()
        for profile in [None,{}, {'layout':{'routeStyle':[]}}, {'layout':{'routeStyle':'unknown'}}]:
            with self.assertRaises(Refusal):R.read(d['texts'],profile)
        for texts in [[],[None],d['texts'][:1],d['texts'][1:],d['texts']+[d['texts'][0]]]:
            with self.assertRaises(Refusal):R.read(texts,d['profile'])
    def test_exact_serialized_identity_and_output_bounds(self):
        for conflict in [False,True]:
            d=data()
            if conflict:d['texts'][-1]=d['texts'][-1].replace('ABCDE 450000N','ABCDE 450030N')
            v=read(d);size=len(encoded({**v,'segments':[]}))+sum(segment_size(s)+bool(i) for i,s in enumerate(v['segments']))
            with patch.object(R,'MAX_OUTPUT_CHARS',size):self.assertEqual(read(d),v)
            with patch.object(R,'MAX_OUTPUT_CHARS',size-1):
                with self.assertRaises(Refusal):read(d)
        d=data();meta=R.identify(d['texts'],d['profile']);size=len(encoded(meta))
        with patch.object(R,'MAX_META_CHARS',size):self.assertEqual(R.identify(d['texts'],d['profile']),meta)
        with patch.object(R,'MAX_META_CHARS',size-1):
            with self.assertRaises(Refusal):R.identify(d['texts'],d['profile'])
    def test_no_source_id_dispatch(self):
        d=data();before=read(d);d['profile'].update(id='other',zone='zz',reader='unregistered');self.assertEqual(read(d),before)

    def test_actual_400_pages_and_401(self):
        d=data();route=d['texts'][0];point=d['texts'][-1];d['texts']=[route]+[I.page(body='',number=i,date='06 JUN 30',amdt='17/30') for i in range(2,201)]+[point]+['AIP XLAND\nMODEL AIS\nENR 4.4-'+str(i)+'\n6 JUN 30\nAIRAC AIP AMDT 17/30' for i in range(2,201)];self.assertEqual(len(d['texts']),400);self.assertEqual(read(d)['stats']['route_documents'],1);d['texts'].append(d['texts'][-1])
        with self.assertRaises(Refusal):read(d)
    def test_point_document_cannot_interrupt_a_cross_page_leg(self):
        d=data('split');head=S.split(day='06 JUN 2030',amdt='017/2030').split('# FGHIJ')[0];tail=S.split(body='# FGHIJ\n450100N\n0100000E',sequence=2,day='06 JUN 2030',amdt='017/2030');d['texts']=[head,d['texts'][-1],tail]
        with self.assertRaises(Refusal):read(d)
    def test_exact_input_char_bound(self):
        d=data();size=sum(map(len,d['texts']))
        with patch.object(R,'MAX_CHARS',size):self.assertTrue(read(d)['points'])
        with patch.object(R,'MAX_CHARS',size-1):
            with self.assertRaises(Refusal):read(d)
    def test_three_known_points_at_the_same_position_keep_distinct_ids(self):
        d=data();d['texts'][-1]=d['texts'][-1].replace('KLMNO 450200N','KLMNO 450000N');self.assertEqual(len(read(d)['points']),3)
    def test_unl_retains_its_published_notation(self):
        d=data('split');d['texts'][0]=d['texts'][0].replace('FL200','UNL');v=read(d);self.assertEqual(v['segments'][0]['upper'],float('inf'))
    def test_native_content_is_unchanged_after_remapping(self):
        d=data('split',first=True);before=copy.deepcopy(d['native']);self.assertEqual(read(d)['segments'][0]['page'],2);self.assertEqual(d['native'],before)

    def test_actual_sixteen_million_text_chars_and_one_more(self):
        d=data();d['texts']=[d['texts'][0]]+[I.page(body='',number=i,date='06 JUN 30',amdt='17/30') for i in range(2,201)]+[d['texts'][-1]]+['AIP XLAND\nMODEL AIS\nENR 4.4-'+str(i)+'\n6 JUN 30\nAIRAC AIP AMDT 17/30' for i in range(2,201)]
        for a,b in [(0,200),(200,400)]:
            remaining=8000000-sum(len(t) for t in d['texts'][a:b])
            for i in range(a,b):
                pieces=[]
                for _ in range(100):
                    if not remaining:break
                    n=min(400,remaining-1);pieces.append(' '*n);remaining-=n+1
                d['texts'][i]='\n'.join(pieces)+('\n' if pieces else '')+d['texts'][i]
            self.assertEqual(remaining,0)
        self.assertEqual(sum(map(len,d['texts'])),16000000);self.assertEqual(len(read(d)['segments']),1);d['texts'][0]='\n'+d['texts'][0]
        with self.assertRaises(Refusal):read(d)

    def test_retained_invented_fixtures_both_families(self):
        folder=ROOT/'tests/fixtures/aip_indexed_points';refs=json.loads((folder/'sources.json').read_text(encoding='utf-8'));self.assertEqual({r['fixture'] for r in refs},{'interleaved.json','split.json'})
        for row in refs:self.assertEqual(len(read(json.loads((folder/row['fixture']).read_text(encoding='utf-8')))['segments']),1)

    def test_exact_retained_fact_and_route_document_caps(self):
        from aip.readers import compact_designators
        d=data();child=interleaved_rnav.read(d['texts'][:1],d['profile'],native=d['native']);point=compact_designators.read(d['texts'][1:],d['profile']);size=len(encoded(point))+len(encoded({**child,'segments':[]}))+sum(segment_size(s)+bool(i) for i,s in enumerate(child['segments']))
        with patch.object(R,'MAX_RETAINED_CHARS',size):self.assertTrue(read(d)['segments'])
        with patch.object(R,'MAX_RETAINED_CHARS',size-1):
            with self.assertRaises(Refusal):read(d)
        n=len(d['texts'][0])
        with patch.object(R,'MAX_DOCUMENT_CHARS',n):self.assertTrue(read(d)['segments'])
        with patch.object(R,'MAX_DOCUMENT_CHARS',n-1):
            with self.assertRaises(Refusal):read(d)

    def test_interleaved_country_before_or_after_page_heading_matches_inherited_layout(self):
        for head in ['AIP LOCAL LANGUAGE ENR 3.2-1','ENR 3.2-1 AIP LOCAL LANGUAGE']:
            d=data();d['texts'][0]=d['texts'][0].replace('ENR 3.2-1',head);self.assertEqual(len(read(d)['segments']),1)

if __name__=='__main__':unittest.main()
