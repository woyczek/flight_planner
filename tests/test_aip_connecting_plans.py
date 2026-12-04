"""Invented owned ENR table texts: supplemental plans, never invented AWY legs."""
import ast,copy,json,sys,time,unittest
from pathlib import Path
from unittest.mock import patch
sys.path[:0]=[str(Path(__file__).resolve().parents[1]/'tools'),str(Path(__file__).resolve().parent)]
import aip_connecting_plans as R
from aip.common import Refusal
from aip_fact_encoding import encoded
from connecting_plans_fixtures import PROFILE,TITLE,DEPARTURE,ARRIVAL,DIRECT,page,sample

class ConnectingPlans(unittest.TestCase):
    def read(self,texts=None,profile=None):return R.read(sample() if texts is None else texts,PROFILE if profile is None else profile)
    def test_stored_invented_fixture_exact_envelopes_and_references(self):
        folder=Path(__file__).parent/'fixtures/connecting_plans';d=json.loads((folder/'tables.json').read_text(encoding='utf-8'));out=R.read(d['texts'],d['profile']);self.assertEqual(out,self.read());self.assertEqual(set(out),{'tables','plans','unread','context','stats'});self.assertEqual(set(R.identify(d['texts'],d['profile'])),{'part','pages','amendments','latest'});self.assertEqual(out['stats']['plans'],7);self.assertFalse(out['unread']);self.assertTrue(all(type(v) is int for v in out['stats'].values()));self.assertEqual(json.loads(encoded(out)),out)
        refs=json.loads((folder/'sources.json').read_text(encoding='utf-8'));self.assertEqual(refs[0]['fixture'],'tables.json');self.assertTrue(refs[0]['reference'].startswith('Page inventée, sur le modèle de '));self.assertTrue(refs[0]['reference'].endswith("Aucune valeur n'est réelle."))
    def test_three_header_forms_have_published_airport_scope(self):
        tables=self.read()['tables'];self.assertEqual([(t['icao'],t['traffic'],t['layout']) for t in tables],[('ZAAA','departure','departure'),('ZAAB','arrival','arrival'),('ZAAC','arrival','arrival-direct')]);self.assertTrue(all(t['requiresReview'] for t in tables));self.assertTrue(all(t['reviewNeeds']==list(R.REVIEW_NEEDS) for t in tables));self.assertTrue(all(t['headerSource'] for t in tables));self.assertEqual(set(tables[0]),{'id','icao','traffic','layout','page','lineStart','lineEnd','headerSource','reviewNeeds','requiresReview'})
    def test_plan_provenance_inline_conditions_and_exact_record(self):
        record=self.read()['plans'][0];self.assertEqual(set(record),{'table','page','line','source','printedLabels','expression','path','rowClauses','requiresReview'});self.assertEqual(record['printedLabels'],['ZENAA','ZENAB']);self.assertEqual(record['rowClauses'],['only during invented trial']);self.assertTrue(record['requiresReview']);self.assertEqual(record['table'],1);self.assertEqual(record['page'],1)
    def test_no_downward_label_or_condition_fill_and_no_geometry(self):
        a,b=self.read()['plans'][:2];self.assertEqual(b['printedLabels'],['ZENAC']);self.assertEqual(b['rowClauses'],[]);self.assertTrue(b['requiresReview']);self.assertFalse({'from','to','nm','trk','lat','lon','status','permission','lower','upper'}&set(a));self.assertFalse({'points','segments'}&set(self.read()))
    def test_prose_and_wrapped_note_are_retained_once_without_interpretation(self):
        out=self.read();self.assertTrue(any('access restrictions' in n['source'] and n['table'] is None for n in out['context']));note=[n for n in out['context'] if 'multi-line' in n['source'] or 'continues on' in n['source']];self.assertEqual(len(note),2);self.assertTrue(all(n['table']==2 for n in note));self.assertEqual(out['stats']['context_lines'],len(out['context']))
    def test_each_nonempty_source_line_is_accounted_for(self):
        texts=sample();out=self.read(texts)
        for number,text in enumerate(texts,1):
            items=[(i,' '.join(v.split())) for i,v in enumerate(text.splitlines(),1) if v.strip()];kept={(v['line'],v['source']) for key in ('plans','unread','context') for v in out[key] if v['page']==number};header_lines={n for t in out['tables'] if t['page']==number for n in range(t['lineStart'],t['lineEnd']+1)}
            for i,line in items:
                if i<=3 or i in header_lines or R.dates.DATE.fullmatch(line) or R.dates.AMDT_SLASH.fullmatch(line):continue
                self.assertIn((i,line),kept)
    def test_path_end_does_not_override_or_assign_a_column_role(self):
        out=self.read([page(body=ARRIVAL+['ZENAA ZENAB ZENAA-DCT-ZENAC'])]);r=out['plans'][0];self.assertEqual(r['printedLabels'],['ZENAA','ZENAB']);self.assertEqual(r['path']['items'][-1]['id'],'ZENAC');self.assertNotIn('starInitial',r)
    def test_multiple_airports_on_one_page_keep_distinct_table_ids(self):
        out=self.read([page(body=DIRECT+['ZAA DCT ZAA']+['ZBAD Arrival Connecting Point Flight Plan','ZBB DCT ZBB'])]);self.assertEqual([t['icao'] for t in out['tables']],['ZAAC','ZBAD']);self.assertEqual([r['table'] for r in out['plans']],[1,2])
    def test_unread_rows_stay_named_and_do_not_erase_neighboring_plans(self):
        bad=['ZENAA ZENAA-ZENAB','ZENAA ZENAB','ZENAA ZENAA-Z8-','ZENAA ZENAA\ufffdZENAB','ZENAA (bad (nested)) ZENAA-Z8-ZENAB','ZENAA-Z8-ZENAB'];out=self.read([page(body=DEPARTURE+['ZENAA ZENAB ZENAA-Z8-ZENAB']+bad+['ZENAA ZENAB ZENAA-Z8-ZENAB'])]);self.assertEqual(len(out['plans']),2);self.assertEqual(len(out['unread']),6);self.assertEqual([r['source'] for r in out['unread']],bad);self.assertTrue(all(r['reason'] in R.UNREAD_REASONS for r in out['unread']));self.assertEqual(out['stats']['unknown_glyph_rows'],1)
    def test_no_space_before_condition_is_still_an_accounted_row(self):
        out=self.read([page(body=DEPARTURE+['ZENAA(only invented trial) ZENAB ZENAA-Z8-ZENAB'])]);self.assertEqual(len(out['plans']),1);self.assertEqual(out['plans'][0]['rowClauses'],['only invented trial'])
    def test_unclosed_context_note_cannot_hide_following_plan_rows(self):
        for suffix in ([],DIRECT+['ZAA DCT ZAA']):
            with self.assertRaises(Refusal):self.read([page(body=DEPARTURE+['(An unclosed invented note','ZENAA ZENAB ZENAA-Z8-ZENAB']+suffix)])
    def test_new_unknown_scope_or_header_never_borrows_previous_airport(self):
        for bad in (['ZBAD Arrival Connecting Point Flight Plan EXTRA'],['ZBAD Arrival Connecting Point','Wrong header Flight Plan'],['ZBAD SID Final Waypoint','ZCCC FRA Departure Connecting Point Flight Plan']):
            with self.assertRaises(Refusal):self.read([page(body=DEPARTURE+['ZENAA ZENAB ZENAA-Z8-ZENAB']+bad+['ZENAA ZENAB ZENAA-Z8-ZENAB'])])
    def test_page_scope_is_never_inherited_from_previous_page(self):
        with self.assertRaises(Refusal):self.read([page(),page(2,['ZENAA ZENAB ZENAA-Z8-ZENAB'])])
    def test_actual_eight_row_clauses_and_nine_then_128_and_129_characters(self):
        for count in (8,9):
            text=page(body=DEPARTURE+['ZENAA '+'(x) '*count+'ZENAA-Z8-ZENAB']);out=self.read([text])
            if count==8:self.assertEqual(len(out['plans'][0]['rowClauses']),8)
            else:self.assertEqual(out['unread'][0]['reason'],'row-conditions')
        for length in (128,129):
            out=self.read([page(body=DEPARTURE+['ZENAA ('+'x'*length+') ZENAA-Z8-ZENAB'])])
            if length==128:self.assertEqual(len(out['plans'][0]['rowClauses'][0]),128)
            else:self.assertEqual(out['unread'][0]['reason'],'row-conditions')
    def test_printed_owner_not_profile_id_selects_the_layout(self):
        d=sample();p={**PROFILE,'id':'unrelated','zone':'yy','reader':'unrelated'};self.assertEqual(self.read(d,p),self.read())
        for text in [d[0].replace('AIP MODEL STATE','AIP OTHER STATE'),d[0].replace('MODEL AIS','OTHER AIS')]:
            with self.assertRaises(Refusal):self.read([text])
        p={'country':'ANOTHER MODEL','publisher':'ANOTHER AIS'};text=page().replace('AIP MODEL STATE','AIP ANOTHER MODEL').replace('MODEL AIS','ANOTHER AIS');self.assertTrue(self.read([text],p)['plans'])
    def test_title_part_page_sequence_and_missing_tables_refuse(self):
        for text in [page().replace('FRA Connecting routes','Unrelated routes'),page().replace('ENR 3.3 - 1','ENR 3.2 - 1'),page().replace('ENR 3.3 - 1','ENR 3.3 - 2'),page(body=['Only invented prose.'])]:
            with self.assertRaises(Refusal):self.read([text])
    def test_date_and_amendment_are_published_not_current_clock(self):
        texts=[page(),page(2,DEPARTURE+['ZENAA ZENAB ZENAA-Z8-ZENAB'],date='04 JAN 30',amdt='010/30')];meta=R.identify(texts,PROFILE);self.assertEqual(meta['latest'],{'date':'2030-01-04','amdt':'010/2030'})
        for text in [page().replace('03 JAN 30','31 FEB 30'),page().replace('AIRAC AMDT 003/30','unread amendment'),page()+'\n03 JAN 30',page()+'\nAIRAC AMDT 004/30']:
            with self.assertRaises(Refusal) as error:self.read([text])
            self.assertEqual(error.exception.reason,'no-amendment')
    def test_input_is_not_mutated(self):
        texts=sample();p=copy.deepcopy(PROFILE);before=copy.deepcopy((texts,p));self.read(texts,p);self.assertEqual((texts,p),before)
    def test_type_control_and_profile_errors_are_closed_refusals(self):
        for texts,p in [(None,PROFILE),([None],PROFILE),([],PROFILE),(['x'],None),(['x'],{}),([page()+'\n\x7f'],PROFILE),([page()+'\n\u202e'],PROFILE)]:
            with self.assertRaises(Refusal):R.read(texts,p)
    def test_actual_200_pages_and_one_more(self):
        texts=[page(i,DEPARTURE+['ZENAA ZENAB ZENAA-Z8-ZENAB']) for i in range(1,201)];self.assertEqual(len(self.read(texts)['tables']),200)
        with self.assertRaises(Refusal):self.read(texts+[page(201)])
    def test_actual_8_tables_per_page_and_one_more(self):
        body=(DEPARTURE+['ZENAA ZENAB ZENAA-Z8-ZENAB'])*8;self.assertEqual(len(self.read([page(body=body)])['tables']),8)
        with self.assertRaises(Refusal):self.read([page(body=body+DEPARTURE+['ZENAA ZENAB ZENAA-Z8-ZENAB'])])
    def test_actual_1024_tables_and_one_more(self):
        body=(DEPARTURE+['ZENAA ZENAB ZENAA-Z8-ZENAB'])*8;texts=[page(i,body) for i in range(1,129)];self.assertEqual(len(self.read(texts)['tables']),1024)
        with self.assertRaises(Refusal):self.read(texts+[page(129)])
    def test_actual_4096_plans_and_one_more(self):
        rows=['ZENAA ZENAA ZENAA']*4096;text=page(body=DEPARTURE+rows);self.assertEqual(len(self.read([text])['plans']),4096)
        with self.assertRaises(Refusal):self.read([page(body=DEPARTURE+rows+rows[:1])])
    def test_actual_4096_unread_rows_and_one_more(self):
        rows=['ZENAA ZENAB']*4096;self.assertEqual(len(self.read([page(body=DEPARTURE+rows)])['unread']),4096)
        with self.assertRaises(Refusal):self.read([page(body=DEPARTURE+rows+rows[:1])])
    def test_actual_10000_context_lines_and_one_more(self):
        rows=['Invented note.']*4999;out=self.read([page(body=DEPARTURE+rows),page(2,DEPARTURE+rows)]);self.assertEqual(len(out['context']),10000)
        with self.assertRaises(Refusal):self.read([page(body=DEPARTURE+rows),page(2,DEPARTURE+rows+rows[:1])])
    def test_actual_24000_input_lines_and_one_more(self):
        text=page();text+='\n'*(24000-len(text.splitlines())+1);self.assertEqual(len(text.splitlines()),24000);self.assertTrue(self.read([text])['plans'])
        with self.assertRaises(Refusal):self.read([text+'\n'])
    def test_actual_400_line_characters_then_one_more(self):
        self.assertTrue(self.read([page(body=DEPARTURE+['x'*400])])['context'])
        with self.assertRaises(Refusal):self.read([page(body=DEPARTURE+['x'*401])])
    def test_actual_200000_page_characters_then_one_more(self):
        text=page();remaining=200000-len(text);padding=('\n'+' '*399)*(remaining//400);padding+='\n'+' '*(remaining%400-1) if remaining%400 else '';text+=padding;self.assertEqual(len(text),200000);self.assertTrue(self.read([text])['plans'])
        with self.assertRaises(Refusal):self.read([text+' '])
    def test_actual_8_million_total_input_characters_then_one_more(self):
        def padded(number,target):
            text=page(number,DEPARTURE+['ZENAA ZENAB ZENAA-Z8-ZENAB']);remaining=target-len(text);text+=('\n'+' '*399)*(remaining//400);text+='\n'+' '*(remaining%400-1) if remaining%400 else '';return text
        last=page(41,DEPARTURE+['ZENAA ZENAB ZENAA-Z8-ZENAB']);texts=[padded(i,200000) for i in range(1,40)]+[padded(40,200000-len(last)),last];self.assertEqual(sum(map(len,texts)),8000000);start=time.monotonic();self.assertEqual(len(self.read(texts)['plans']),41);self.assertLess(time.monotonic()-start,5)
        texts[-2]+=' '
        with self.assertRaises(Refusal):self.read(texts)
    def test_exact_identification_output_and_one_below(self):
        text=sample();expected=R.identify(text,PROFILE);size=len(encoded(expected))
        with patch.object(R,'MAX_META_CHARS',size):self.assertEqual(R.identify(text,PROFILE),expected)
        with patch.object(R,'MAX_META_CHARS',size-1):
            with self.assertRaises(Refusal):R.identify(text,PROFILE)
    def test_exact_reading_output_and_one_below(self):
        text=sample();expected=self.read(text);size=len(encoded(expected))
        with patch.object(R,'MAX_OUTPUT_CHARS',size):self.assertEqual(self.read(text),expected)
        with patch.object(R,'MAX_OUTPUT_CHARS',size-1):
            with self.assertRaises(Refusal):self.read(text)
    def test_cumulative_fact_charge_and_final_envelope(self):
        text=sample();expected=self.read(text);size=len(encoded(expected))
        with patch.object(R,'MAX_FACT_CHARS',size):self.assertEqual(self.read(text),expected)
        with patch.object(R,'MAX_FACT_CHARS',size-1):
            with self.assertRaises(Refusal):self.read(text)
    def test_actual_fact_expansion_over_eight_million_refuses(self):
        expression='ZENAA'+('-Z8-ZENAB'*32);row='ZENAA '+expression;texts=[page(i,DEPARTURE+[row]*min(600,4096-(i-1)*600)) for i in range(1,8)];start=time.monotonic()
        with self.assertRaises(Refusal):self.read(texts)
        self.assertLess(time.monotonic()-start,8)
    def test_actual_eight_header_lines_then_nine(self):
        header=['ZAAA','SID','Final','Waypoint','ZAAA','FRA Departure','Connecting Point','Flight Plan'];self.assertEqual(len(self.read([page(body=header+['ZENAA ZENAB ZENAA-Z8-ZENAB'])])['tables']),1);header[5:6]=['FRA','Departure']
        with self.assertRaises(Refusal):self.read([page(body=header+['ZENAA ZENAB ZENAA-Z8-ZENAB'])])
    def test_no_io_process_dynamic_names_or_source_id_dispatch(self):
        tree=ast.parse(Path(R.__file__).read_text(encoding='utf-8'));self.assertFalse(any(isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id in ('open','eval','exec','__import__') for n in ast.walk(tree)));self.assertFalse(any(isinstance(n,ast.Subscript) and isinstance(n.value,ast.Name) and n.value.id=='profile' and isinstance(n.slice,ast.Constant) and n.slice.value in ('id','zone','reader') for n in ast.walk(tree)))
if __name__=='__main__':unittest.main()
