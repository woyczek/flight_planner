"""Invented physical table cells, complete retained scope and exact boundaries."""
import ast,copy,json,sys,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'tools'),str(ROOT/'tests')]
import aip_connecting_columns as R
from aip.common import Refusal
from aip_fact_encoding import encoded
from connecting_columns_fixtures import PROFILE,fixture,texts,word


def run(native=None,source=None):
    if native is None:t,d=fixture();native=[d];source=[t]
    return R.read(source if source is not None else [texts(d) for d in native],PROFILE,native=native)


def many(tables=1,count=3,page=1,merge=0):
    _,d=fixture(count=count,page=page,merge=merge)
    for i in range(1,tables):
        _,other=fixture(count=count,page=page,merge=merge);shift=i*(80+count*16)
        for w in other['words']:
            if w['top']>=95:
                w.update(top=w['top']+shift,bottom=w['bottom']+shift);d['words'].append(w)
        d['rules'] += [dict(r,top=r['top']+shift) for r in other['rules']]
    return d


class ConnectingColumns(unittest.TestCase):
    def test_exact_contract_positions_and_purity(self):
        _,d=fixture();before=copy.deepcopy(d);v=run([d]);self.assertEqual(d,before);self.assertEqual(set(v),{'identification','tables','context','stats'});t=v['tables'][0];self.assertEqual(set(t),{'id','page','icao','layout','columns','box','cells','rows','reviewNeeds','requiresReview','headerWords','rules'});self.assertEqual(set(t['cells'][0]),{'id','column','rowStart','rowEnd','span','text','words','label'});self.assertEqual(set(t['rows'][0]),{'index','cells','expression','path','rowClauses','unread'});self.assertEqual(t['box'],[40,95,900,158]);self.assertEqual(t['cells'][0]['words'][0]['box'],[50,114,60,118]);self.assertTrue(all(type(n) is int for n in v['stats'].values()))
    def test_first_column_merged_cell_is_shared_not_textually_filled(self):
        t=run()['tables'][0];self.assertEqual([r['cells'][0] for r in t['rows']],[1,1,1]);self.assertEqual((t['cells'][0]['rowStart'],t['cells'][0]['rowEnd']),(1,3));self.assertEqual(t['cells'][0]['text'],'ZENAA');self.assertEqual(t['cells'][0]['span'],[110,158])
    def test_middle_merged_cell_is_shared_not_a_point_alias(self):
        t,d=fixture('arrival',1);v=run([d],[t])['tables'][0];refs=[r['cells'][1] for r in v['rows']];self.assertEqual(len(set(refs)),1);self.assertEqual(v['columns'][1]['role'],'arrival-initial')
    def test_all_three_forms_and_direct_endpoints(self):
        for shape,merge in [('departure',0),('arrival',1),('arrival-direct',None)]:
            t,d=fixture(shape,merge);v=run([d],[t])['tables'][0];self.assertEqual(v['layout'],shape);self.assertTrue(v['rows'][0]['path']);self.assertEqual(v['columns'][-1]['role'],'flight-plan')
    def test_all_invented_fixture_files_replay(self):
        p=ROOT/'tests/fixtures/connecting_columns';values=json.loads((p/'tables.json').read_text(encoding='utf-8'));refs=json.loads((p/'sources.json').read_text(encoding='utf-8'));self.assertEqual(refs[0]['fixture'],'tables.json');self.assertIn('invent',refs[0]['reference'])
        for d in values.values():self.assertTrue(run(d['native'],d['texts'])['tables'])
    def test_condition_inside_merged_label_cell_is_not_dropped(self):
        _,d=fixture();d['words'] += [word('(jet',50,122),word('only)',65,122)];v=run([d]);cell=v['tables'][0]['cells'][0];self.assertEqual(cell['text'],'ZENAA (jet only)');self.assertEqual(cell['label'],{'id':'ZENAA','clauses':['jet only'],'unread':None});self.assertEqual(cell['rowEnd'],3);self.assertTrue(v['tables'][0]['requiresReview']);self.assertIn('condition-interpretation',v['tables'][0]['reviewNeeds'])
    def test_row_clause_stays_on_its_plan_only(self):
        _,d=fixture();d['words'] += [word('(jet',650,114),word('only)',665,114)];rows=run([d])['tables'][0]['rows'];self.assertEqual(rows[0]['rowClauses'],['jet only']);self.assertEqual(rows[1]['rowClauses'],[])
    def test_missing_link_unknown_glyph_and_unbalanced_clause_retained_unread(self):
        for expression,reason in [('ZENAA–ZENAB','plan-syntax'),('ZENAA-ZENAB','plan-syntax'),('ZENAA (x','row-conditions'),('�','plan-syntax')]:
            _,d=fixture();w=next(w for w in d['words'] if w['top']==114 and w['x0']==450);w['text']=expression.replace(' ','-') if reason!='row-conditions' else 'ZENAA';
            if reason=='row-conditions':d['words'].append(word('(x',650,114))
            v=run([d]);self.assertEqual(v['tables'][0]['rows'][0]['unread'],reason);self.assertIsNone(v['tables'][0]['rows'][0]['path']);self.assertEqual(v['stats']['rows'],3)
    def test_all_printed_words_appear_once_in_cells_or_context_or_headers(self):
        _,d=fixture();v=run([d]);body=sum(len(c['words']) for c in v['tables'][0]['cells']);outside=len(v['context'][0]['words']);header=sum(1 for w in d['words'] if w['top']==100);self.assertEqual(body+outside+header,len(d['words']))
    def test_missing_or_different_native_tokens_refuse(self):
        source,d=fixture();d['words'][0]['text']='ZAAB'
        with self.assertRaisesRegex(Refusal,'text mismatch'):run([d],[source])
    def test_native_sequence_and_count_refuse(self):
        t,d=fixture();d['page']=2
        with self.assertRaises(Refusal):run([d],[t])
        with self.assertRaises(Refusal):run([],[t])
    def test_printed_owner_and_amendment_are_required(self):
        t,d=fixture()
        for source in [t.replace('MODEL STATE','OTHER STATE'),t.replace('06 JUN 2030',''),t.replace('ENR 3.3','ENR 3.2')]:
            with self.assertRaises(Refusal):run([d],[source])
    def test_no_country_prefix_or_source_id_dispatch(self):
        t,d=fixture();profile={**PROFILE,'id':'other','zone':'unrelated','reader':'unknown'};self.assertEqual(R.read([t],profile,native=[d]),run([d],[t]));self.assertEqual(run([d])['tables'][0]['icao'],'ZAAA')
    def test_rule_crossing_word_is_refused(self):
        _,d=fixture();d['rules'].append({'x0':40,'x1':900,'top':116})
        with self.assertRaises(Refusal):run([d])
    def test_column_crossing_word_is_refused(self):
        _,d=fixture();w=next(w for w in d['words'] if w['top']==114 and w['x0']==50);w['x1']=260
        with self.assertRaises(Refusal):run([d])
    def test_header_airports_must_agree(self):
        _,d=fixture();next(w for w in d['words'] if w['top']==100 and w['x0']==250)['text']='ZAAB'
        with self.assertRaises(Refusal):run([d])
    def test_unsupported_header_does_not_borrow_scope(self):
        d=many(2);next(w for w in d['words'] if w['top']>180 and w['text']=='SID')['text']='UNKNOWN'
        with self.assertRaises(Refusal):run([d])
    def test_table_closure_and_header_rules_required(self):
        for top in [95,110,158]:
            _,d=fixture();d['rules']=[r for r in d['rules'] if r['top']!=top]
            with self.assertRaises(Refusal):run([d])
    def test_ambiguous_overlap_is_refused_inside_body(self):
        _,d=fixture();w=copy.deepcopy(next(w for w in d['words'] if w['top']==114));w['x0']+=1;d['words'].append(w)
        with self.assertRaises(Refusal):run([d])
    def test_ambiguous_diagram_outside_table_is_kept_as_context(self):
        _,d=fixture();d['words'] += [word('map',30,80),word('map',31,80)];self.assertTrue(run([d])['tables'])
    def test_deep_or_nonfinite_native_data_only_raises_refusal(self):
        for d in [None,dict(fixture()[1],extra=[[[[]]]]),dict(fixture()[1],width=float('nan'))]:
            with self.assertRaises(Refusal):run([d],['x'])
    def test_actual_eight_tables_and_nine(self):
        self.assertEqual(run([many(8)])['stats']['tables'],8)
        with self.assertRaises(Refusal):run([many(9)])
    def test_actual_200_pages_and_201(self):
        native=[fixture(count=1,page=i)[1] for i in range(1,201)];self.assertEqual(run(native)['stats']['pages'],200);native.append(fixture(count=1,page=201)[1])
        with self.assertRaises(Refusal):run(native)
    def test_actual_1024_tables_and_1025(self):
        native=[many(8,count=1,page=i) for i in range(1,129)];self.assertEqual(run(native)['stats']['tables'],1024);native.append(many(page=129,count=1))
        with self.assertRaisesRegex(Refusal,'table count'):run(native)
    def test_actual_4096_rows_and_4097(self):
        native=[fixture(count=128,page=i)[1] for i in range(1,33)];self.assertEqual(run(native)['stats']['rows'],4096);native.append(fixture(count=1,page=33)[1])
        with self.assertRaisesRegex(Refusal,'row count'):run(native)
    def test_actual_12288_cells_and_more(self):
        native=[fixture(count=128,page=i,merge=None)[1] for i in range(1,33)];self.assertEqual(run(native)['stats']['cells'],12288);native.append(fixture(count=1,page=33,merge=None)[1])
        with self.assertRaisesRegex(Refusal,'cell count'):run(native)
    def test_exact_input_output_and_context_caps(self):
        _,d=fixture();v=run([d])
        for key,size in [('MAX_INPUT_CHARS',len(encoded(d))),('MAX_OUTPUT_CHARS',len(encoded(v))),('MAX_CONTEXT_WORDS',v['stats']['context_words'])]:
            with patch.object(R,key,size):self.assertEqual(run([d]),v)
            with patch.object(R,key,size-1):
                with self.assertRaises(Refusal):run([d])
    def test_actual_rule_limit_and_one_more(self):
        _,d=fixture();d['rules'] += [dict(d['rules'][0]) for _ in range(R.MAX_RULES-len(d['rules']))];self.assertTrue(run([d]));d['rules'].append(dict(d['rules'][0]))
        with self.assertRaisesRegex(Refusal,'rule count'):run([d])
    def test_actual_cell_text_4000_and_4001(self):
        _,d=fixture(count=16);remaining=R.MAX_CELL_CHARS-5;j=0
        while remaining:
            n=min(399,remaining-1);d['words'].append(word('x'*n,50,122+j*16,width=120));remaining-=n+1;j+=1
        self.assertEqual(len(run([d])['tables'][0]['cells'][0]['text']),4000);d['words'][-1]['text']+='x'
        with self.assertRaisesRegex(Refusal,'cell text'):run([d])
    def test_actual_context_and_native_character_caps(self):
        native=[fixture(count=1,page=i)[1] for i in range(1,201)]
        # Count the actual envelope once; every added word is outside every table.
        baseline=run(native)['stats']['context_words'];remaining=R.MAX_CONTEXT_WORDS-baseline
        for i,d in enumerate(native):
            count=min(500,remaining);remaining-=count
            for j in range(count):d['words'].append(word('x',40+(j%40)*10,2500+(j//40)*8,width=2))
        self.assertEqual(remaining,0);self.assertEqual(run(native)['stats']['context_words'],100000)
        native[-1]['words'].append(word('x',40,3500,width=2))
        with self.assertRaisesRegex(Refusal,'context word'):run(native)
        native[-1]['words'].pop();remaining=R.MAX_INPUT_CHARS-sum(len(encoded(d)) for d in native);self.assertGreater(remaining,0)
        for d in native:
            for w in d['words']:
                n=min(128-len(w['font']),remaining);w['font']+='f'*n;remaining-=n
        self.assertEqual(remaining,0);self.assertEqual(sum(len(encoded(d)) for d in native),16000000);self.assertTrue(run(native)['tables'])
        w=next(w for d in reversed(native) for w in reversed(d['words']) if len(w['font'])<128);w['font']+='f'
        with self.assertRaisesRegex(Refusal,'native input'):run(native)
    def test_missing_last_full_rule_cannot_hide_a_plan_as_context(self):
        _,d=fixture(merge=None);d['rules']=[r for r in d['rules'] if r['top']!=158]
        with self.assertRaisesRegex(Refusal,'orphan'):run([d])
    def test_false_header_plan_cannot_inherit_prior_airport(self):
        d=many(2);w=next(w for w in d['words'] if w['top']>180 and w['text']=='Flight');w['text']='Wrong'
        with self.assertRaises(Refusal):run([d])
    def test_unknown_label_is_structured_without_a_repaired_point(self):
        _,d=fixture();next(w for w in d['words'] if w['top']==114 and w['x0']==50)['text']='UNKNOWN';v=run([d]);c=v['tables'][0]['cells'][0];self.assertEqual(c['label'],{'id':None,'clauses':[],'unread':'label-syntax'});self.assertEqual(v['stats']['unread_labels'],1);self.assertEqual(v['stats']['rows'],3)
    def test_empty_label_does_not_inherit_the_previous_cell(self):
        _,d=fixture(merge=None);d['words']=[w for w in d['words'] if not(w['top']==130 and w['x0']==50)];v=run([d]);t=v['tables'][0];c=t['cells'][t['rows'][1]['cells'][0]-1];self.assertEqual(c['label']['unread'],'label-missing');self.assertIsNone(c['label']['id'])
    def test_unknown_label_clause_is_retained_and_never_activated(self):
        _,d=fixture();d['words'] +=[word('(ATC',50,122),word('approval)',65,122)];c=run([d])['tables'][0]['cells'][0];self.assertEqual(c['label']['clauses'],['ATC approval']);self.assertNotIn('available',c);self.assertEqual(c['rowEnd'],3)
    def test_label_condition_128_chars_and_one_more(self):
        for count,reason in [(128,None),(129,'row-conditions')]:
            _,d=fixture();d['words'].append(word('('+'x'*count+')',50,122,width=120));self.assertEqual(run([d])['tables'][0]['cells'][0]['label']['unread'],reason)
    def test_header_height_48_and_one_beyond(self):
        for delta,success in [(0,True),(.01,False)]:
            _,d=fixture();waypoint=next(w for w in d['words'] if w['top']==100 and w['text']=='Waypoint');waypoint.update(x0=50,x1=68,top=144+delta,bottom=148+delta)
            for w in d['words']:
                if w is not waypoint and w['top']>100:w.update(top=w['top']+40,bottom=w['bottom']+40)
            for r in d['rules']:
                if r['top']>95:r['top']+=40
            if success:self.assertTrue(run([d])['tables'])
            else:
                with self.assertRaises(Refusal):run([d])
    def test_malformed_plan_cell_is_not_a_bridge_across_its_neighbours(self):
        _,d=fixture();next(w for w in d['words'] if w['top']==130 and w['x0']==450)['text']='UNKNOWN';rows=run([d])['tables'][0]['rows'];self.assertIsNone(rows[1]['path']);self.assertEqual(rows[1]['unread'],'plan-syntax');self.assertTrue(rows[0]['path']);self.assertTrue(rows[2]['path'])
    def test_all_word_boxes_and_rules_are_retained_exactly_once(self):
        from collections import Counter
        _,d=fixture();v=run([d]);t=v['tables'][0];kept=t['headerWords']+v['context'][0]['words']+[w for c in t['cells'] for w in c['words']]
        expected=[{'text':w['text'],'box':[w['x0'],w['top'],w['x1'],w['bottom']],'font':w['font']} for w in d['words']]
        self.assertEqual(Counter(map(encoded,kept)),Counter(map(encoded,expected)));self.assertEqual(Counter(map(encoded,t['rules']+v['context'][0]['rules'])),Counter(map(encoded,d['rules'])))
    def test_four_header_rows_pass_five_refuse(self):
        for extra in [False,True]:
            _,d=fixture()
            for w in d['words']:
                if w['top']>100:w.update(top=w['top']+30,bottom=w['bottom']+30)
                elif w['top']==100 and w['x0']<250 and w['text'] in ('SID','Final','Waypoint'):
                    w.update(x0=50,x1=68,top={'SID':110,'Final':120,'Waypoint':130}[w['text']],bottom={'SID':114,'Final':124,'Waypoint':134}[w['text']])
            for r in d['rules']:
                if r['top']>95:r['top']+=30
            if extra:
                w=next(w for w in d['words'] if w['top']==100 and w['text']=='Point');w.update(x0=250,x1=264,top=140,bottom=144)
                with self.assertRaises(Refusal):run([d])
            else:self.assertTrue(run([d])['tables'])
    def test_eight_label_clauses_pass_nine_remain_explicitly_unread(self):
        for count,reason in [(8,None),(9,'row-conditions')]:
            _,d=fixture(count=16)
            for i in range(count):d['words'].append(word('(x)',50,122+i*16))
            value=run([d])['tables'][0]['cells'][0]['label'];self.assertEqual(value['unread'],reason)
            if reason is None:self.assertEqual(value['clauses'],['x']*8)
    def test_no_io_process_dynamic_code_or_registry_dependencies(self):
        tree=ast.parse((ROOT/'tools/aip_connecting_columns.py').read_text(encoding='utf-8'));self.assertFalse(any(isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id in ('open','eval','exec','compile','__import__') for n in ast.walk(tree)));self.assertFalse(any(isinstance(n,ast.Import) and any(a.name.split('.')[0] in ('os','subprocess','socket','pathlib','requests') for a in n.names) for n in ast.walk(tree)))

if __name__=='__main__':unittest.main()
