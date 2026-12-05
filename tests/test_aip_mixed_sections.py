"""Invented mixed subsection source, refusal and actual limit proofs."""
import copy,json,sys,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'tools'),str(ROOT/'tests')]
import aip_mixed_sections as R
from aip.common import Refusal
from aip_fact_encoding import encoded
from mixed_sections_fixtures import PROFILE,page


def read(text=None):return R.read([page()] if text is None else text,PROFILE)


class MixedSections(unittest.TestCase):
    def test_exact_contract_and_subsection_scope(self):
        v=read();self.assertEqual(set(v),{'identification','sections','clauses','context','stats'});s=v['sections'][0];self.assertEqual(set(s),{'part','scope','number','publishedNil','state','source','requiresReview'});self.assertEqual((s['scope'],s['number'],s['publishedNil']),('subsection','1',True));self.assertFalse(v['sections'][1]['publishedNil']);self.assertNotIn('routeSections',v['identification']);self.assertNotIn('segments',v);self.assertTrue(all(type(x) is int for x in v['stats'].values()))
    def test_exact_clause_reference_and_source_shape(self):
        c=read()['clauses'][0];self.assertEqual(set(c),{'section','number','source','references','unreadReferences','requiresReview'});self.assertEqual(set(c['source'][0]),{'page','line','text'});self.assertEqual(set(c['references'][0]),{'part','page','line','token'});self.assertEqual([r['part'] for r in c['references']],['8.7','9.2'])
    def test_reference_duplicates_and_order_are_preserved(self):
        text=page().replace('ENR 9.2.','ENR 8.7.');self.assertEqual([r['part'] for r in read([text])['clauses'][0]['references']],['8.7','8.7'])
    def test_equipment_prose_is_never_an_activation_or_level_permission(self):
        c=read()['clauses'][1];self.assertIn('model sensor',c['source'][0]['text']);self.assertTrue(c['requiresReview']);self.assertNotIn('available',c);self.assertNotIn('lower',c)
    def test_bad_or_missing_reference_remains_structured(self):
        for value in ['invalid','99.999','']:
            text=page().replace('See ENR 8.7 and ENR 9.2.','See ENR '+value);v=read([text]);c=v['clauses'][0];self.assertEqual(c['references'],[]);self.assertEqual(c['unreadReferences'][0]['reason'],'reference-syntax');self.assertEqual(v['stats']['unread_references'],1)
    def test_section_one_not_exactly_nil_is_explicitly_unread(self):
        for replacement in ['NIL except by approval','Z801 ZENAA ZENAB','NIL\nNote']:
            v=read([page().replace('\nNIL\n','\n'+replacement+'\n')]);self.assertFalse(v['sections'][0]['publishedNil']);self.assertEqual(v['sections'][0]['state'],'unread');self.assertEqual(v['stats']['unread_sections'],1)
    def test_no_scope_inheritance_across_unknown_headings(self):
        with self.assertRaises(Refusal):read([page().replace('2.2.','3. OTHER ROUTES\n2.2.')])
    def test_missing_repeated_or_misordered_heading_refuses(self):
        for value in [page().replace('2. DESCRIPTION OF FREE ROUTE AIRSPACE (FRA)',''),page().replace('NIL','1. OTHER SPECIFICALLY DESIGNATED ROUTES'),page().replace('1. OTHER SPECIFICALLY DESIGNATED ROUTES','2. DESCRIPTION OF FREE ROUTE AIRSPACE (FRA)')]:
            with self.assertRaises(Refusal):read([value])
    def test_split_bilingual_heading_preserves_its_source_lines(self):
        prefix='2. BESCHREIBUNG DES LUFTRAUMS MIT FREIER\nSTRECKENFÜHRUNG (FRA)\n';v=read([page().replace('2. DESCRIPTION',prefix+'2. DESCRIPTION')]);self.assertTrue(v['sections'][0]['publishedNil']);self.assertEqual(v['sections'][1]['source'][0]['text'],prefix.splitlines()[0])
    def test_incomplete_or_repeated_split_heading_refuses(self):
        for prefix in ['STRECKENFÜHRUNG (FRA)\n','2. BESCHREIBUNG DES LUFTRAUMS MIT FREIER\n','2. BESCHREIBUNG DES LUFTRAUMS MIT FREIER\nSTRECKENFÜHRUNG (FRA)\nSTRECKENFÜHRUNG (FRA)\n']:
            with self.assertRaises(Refusal):read([page().replace('2. DESCRIPTION',prefix+'2. DESCRIPTION')])
    def test_repeated_clause_number_keeps_both_printed_versions(self):
        v=read([page().replace('2.2. A model sensor','2.1. Another printed wording\n2.2. A model sensor')]);self.assertEqual(len(v['clauses']),2);self.assertEqual(len(v['clauses'][0]['source']),2)
    def test_nonconsecutive_and_unnumbered_requirements_are_not_guessed(self):
        v=read([page().replace('2.2.','2.9.')]);self.assertEqual(v['clauses'][1]['number'],9)
        for text in [page().replace('2.1. ','').replace('2.2. ',''),page().replace('2.2.','2.1.').replace('2.1. See','2.9. See')]:
            with self.assertRaises(Refusal):read([text])
    def test_owner_amendment_and_page_identity_required(self):
        for text in [page().replace('MODEL STATE','OTHER STATE'),page().replace('MODEL AIS','OTHER AIS'),page().replace('06 JUN 2030','31 FEB 2030'),page().replace('AMDT 17','AMDT ?'),page().replace('ENR 3.3-1','ENR 3.3-2')]:
            with self.assertRaises(Refusal):read([text])
    def test_exact_32_pages_and_33(self):
        values=[page()]+[page(['2.2. continued'],i) for i in range(2,33)];self.assertEqual(read(values)['stats']['pages'],32);values.append(page(['2.2. continued'],33))
        with self.assertRaises(Refusal):read(values)
    def test_exact_128_clauses_and_129(self):
        head=['1. OTHER SPECIFICALLY DESIGNATED ROUTES','NIL','2. DESCRIPTION OF FREE ROUTE AIRSPACE (FRA)'];body=head+['2.'+str(i)+'. model' for i in range(1,129)];self.assertEqual(read([page(body)])['stats']['clauses'],128);body.append('2.129. model')
        with self.assertRaises(Refusal):read([page(body)])
    def test_exact_128_clause_lines_and_129(self):
        text=page().replace('2.2. A model sensor is required below a model boundary.','2.2. note\n'+'note\n'*127);self.assertEqual(len(read([text])['clauses'][1]['source']),128)
        with self.assertRaises(Refusal):read([text.replace('2.2. note','2.2. note\nnote')])
    def test_exact_1024_reference_candidates_and_1025(self):
        lines=['2.1. ENR 8.7']+['ENR 8.7 '*32 for _ in range(31)]+['ENR 8.7 '*31];text=page(['1. OTHER SPECIFICALLY DESIGNATED ROUTES','NIL','2. DESCRIPTION OF FREE ROUTE AIRSPACE (FRA)']+lines);self.assertEqual(read([text])['stats']['references'],1024)
        with self.assertRaises(Refusal):read([text.replace('2.1. ENR 8.7','2.1. ENR 8.7 ENR 8.7')])
    def test_raw_line_400_and_401(self):
        text=page().replace('2.2. A model sensor is required below a model boundary.','2.2. '+'x'*395);self.assertTrue(read([text])['clauses'])
        with self.assertRaises(Refusal):read([text.replace('2.2. x','2.2. xx')])
    def test_text_controls_wrong_types_and_profile_values_refuse(self):
        for values in [None,[],['x\u200b'],[None]]:
            with self.assertRaises(Refusal):R.read(values,PROFILE)
        with self.assertRaises(Refusal):R.read([page()],dict(PROFILE,country=True))
    def test_exact_serialized_output_and_text_input_caps(self):
        source=page();v=read()
        for name,value in [('MAX_CHARS',len(source)),('MAX_PAGE_CHARS',len(source)),('MAX_OUTPUT_CHARS',len(encoded(v))),('MAX_LINES',len(source.splitlines()))]:
            with patch.object(R,name,value):self.assertEqual(read(),v)
            with patch.object(R,name,value-1):
                with self.assertRaises(Refusal):read()
    def test_no_mutation_or_source_id_dispatch(self):
        text=[page()];before=copy.deepcopy(text);v=R.read(text,dict(PROFILE,id='unknown',zone='zz',reader='other'));self.assertEqual(v,read());self.assertEqual(text,before)
    def test_all_body_and_context_lines_retained_with_original_numbers(self):
        v=read();records=v['context']+[r for s in v['sections'] for r in s['source']];self.assertEqual(sorted(r['line'] for r in records),list(range(1,len(page().splitlines())+1)))

    def test_country_prefix_is_not_printed_ownership(self):
        with self.assertRaises(Refusal):read([page().replace('AIP MODEL STATE','AIP MODEL STATE EXTRA')])
    def test_malformed_number_cannot_hide_inside_a_previous_clause(self):
        for number in ['2.0.','2.001.','2.2.1.','2.2']:
            with self.assertRaises(Refusal):read([page().replace('2.2.',number)])
    def test_actual_6000_lines_and_one_more(self):
        bodies=[['1. OTHER SPECIFICALLY DESIGNATED ROUTES','NIL','2. DESCRIPTION OF FREE ROUTE AIRSPACE (FRA)']]+[[] for _ in range(11)]
        # Twelve independent page identities plus a single continued section.
        number=1
        for i,b in enumerate(bodies):
            for k in range(494 if i<11 else 491):
                b.append('2.'+str(number)+'. note' if k%100==0 else 'note')
                if k%100==0:number+=1
        source=[page(b,i+1) for i,b in enumerate(bodies)];self.assertEqual(sum(len(s.splitlines()) for s in source),6000);self.assertEqual(read(source)['stats']['source_lines'],6000)
        source[-1]=source[-1].replace('ENR 3.3-12','note\nENR 3.3-12')
        with self.assertRaisesRegex(Refusal,'line count'):read(source)
    def test_actual_two_million_text_characters_and_one_more(self):
        # Spread bounded words across source lines; use new clauses to bound scope.
        source=[];bodies=[];clause=1
        for i in range(12):
            b=['1. OTHER SPECIFICALLY DESIGNATED ROUTES','NIL','2. DESCRIPTION OF FREE ROUTE AIRSPACE (FRA)'] if i==0 else []
            for k in range(450):
                b.append('2.'+str(clause)+'. ' if k%100==0 else '')
                if k%100==0:clause+=1
            bodies.append(b)
        # Nonempty source lines and exact raw total, including all page footers.
        source=[page([v if v.startswith(('1.','NIL','2. DESCRIPTION')) else v+'x' for v in b],i+1) for i,b in enumerate(bodies)];remaining=R.MAX_CHARS-sum(map(len,source));self.assertGreater(remaining,0)
        for i,b in enumerate(bodies):
            for j,value in enumerate(b):
                if value.startswith(('1.','NIL','2. DESCRIPTION')):continue
                n=min(399-len(value),remaining);b[j]=value+'x'*(n+1);remaining-=n
        self.assertEqual(remaining,0);source=[page(b,i+1) for i,b in enumerate(bodies)];self.assertEqual(sum(map(len,source)),2000000);self.assertTrue(read(source)['clauses'])
        source[-1]=source[-1].replace('2.60. ','2.60. x',1);self.assertEqual(sum(map(len,source)),2000001)
        with self.assertRaises(Refusal):read(source)

    def test_retained_invented_fixture_and_reference(self):
        folder=ROOT/'tests/fixtures/mixed_sections';source=(folder/'sections.txt').read_text(encoding='utf-8');self.assertEqual(source.strip(),page());self.assertEqual(read([source])['stats']['sections'],2);self.assertEqual(json.loads((folder/'sources.json').read_text(encoding='utf-8'))[0]['fixture'],'sections.txt')
    def test_actual_page_200000_chars_and_one_more(self):
        body=['1. OTHER SPECIFICALLY DESIGNATED ROUTES','NIL','2. DESCRIPTION OF FREE ROUTE AIRSPACE (FRA)']
        for k in range(500):body.append('2.'+str(k//100+1)+'. x' if k%100==0 else 'x')
        remaining=R.MAX_PAGE_CHARS-len(page(body));self.assertGreater(remaining,0)
        for i in range(3,len(body)):
            count=min(400-len(body[i]),remaining);body[i]+='x'*count;remaining-=count
        self.assertEqual(remaining,0);text=page(body);self.assertEqual(len(text),200000);self.assertTrue(read([text])['clauses'])
        with self.assertRaises(Refusal):read([text+'x'])

if __name__=='__main__':unittest.main()
