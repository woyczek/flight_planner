"""Invented Annex-15 source records, bounds and absence of operating claims."""
import ast,json,sys,unittest
from pathlib import Path
from unittest.mock import patch
sys.path[:0]=[str(Path(__file__).resolve().parents[1]/'tools'),str(Path(__file__).parent)]
import aip_html_navaid_records as R
from aip.common import Refusal
from aip_fact_encoding import encoded
from html_navaid_records_fixtures import page,row,HEADERS

class Records(unittest.TestCase):
    def test_exact_envelope_record_and_source_contract(self):
        d=R.read(page());self.assertEqual(set(d),{'records','rejected','context','stats'});r=d['records'][0];self.assertEqual(set(r),{'id','kind','coordinates','source','cells','requiresReview','unread'});self.assertEqual(set(r['coordinates']),{'latDms','lonDms','tail'});self.assertTrue(all(type(v)is int for v in d['stats'].values()))
    def test_all_three_layouts_keep_id_kind_and_source_cells(self):
        for style in (7,8,10):
            d=R.read(page(style=style));self.assertFalse(d['rejected']);self.assertEqual(d['records'][0]['id'],'Z0000');self.assertEqual(d['records'][0]['kind'],'VORDME');self.assertEqual(len(d['records'][0]['cells']),style)
    def test_compact_and_symbol_positions_have_the_same_source_dms(self):
        for style in (7,8,10):
            r=R.read(page(style=style))['records'][0];self.assertEqual(r['coordinates']['latDms'].replace('.0',''),'520000N');self.assertEqual(r['coordinates']['lonDms'].replace('.0',''),'0110000E')
    def test_coordinate_tail_is_not_a_permission_or_altitude(self):
        r=R.read(page(style=10))['records'][0];self.assertEqual(r['coordinates']['tail'],'60NM FL250');self.assertNotIn('upper',r);self.assertNotIn('available',r)
    def test_no_datum_position_frequency_or_schedule_is_invented(self):
        r=R.read(page())['records'][0];self.assertNotIn('lat',r);self.assertNotIn('datum',r);self.assertNotIn('frequencyHz',r);self.assertTrue(r['requiresReview']);self.assertEqual(set(r['unread']),{'datum-unqualified','frequency-uninterpreted','hours-uninterpreted','elevation-uninterpreted'})
    def test_bad_position_rejects_only_its_row(self):
        for pos in ('910000N 0110000E','526000N 0110000E','520060N 0110000E','520000N 1810000E','0110000E 520000N','NaN 11'):
            d=R.read(page(row()+row(1,position=pos)));self.assertEqual(len(d['records']),1);self.assertEqual(d['rejected'][0]['reason'],'unread-coordinate')
    def test_exact_poles_and_fractional_limit(self):
        self.assertEqual(len(R.read(page(row(position='900000N 1800000E')))['records']),1)
        self.assertFalse(R.read(page(row(position='900000.000001N 1800000E')))['records'])
        self.assertEqual(len(R.read(page(row(position='520000.123456N 0110000E')))['records']),1)
        self.assertFalse(R.read(page(row(position='520000.1234567N 0110000E')))['records'])
    def test_row_identity_and_visible_identity_must_agree(self):
        d=R.read(page(row().replace('>Z0000<','>Z0001<')));self.assertFalse(d['records']);self.assertEqual(d['rejected'][0]['reason'],'bad-identity')
    def test_unknown_service_is_not_guessed(self):
        self.assertFalse(R.read(page(row(style=10).replace('>VOR-DME<','>VO-RDM-E<'),style=10))['records'])
    def test_conflicting_occurrences_are_all_rejected(self):
        d=R.read(page(row()+row(position='530000N 0110000E')+row()));self.assertFalse(d['records']);self.assertEqual(d['stats']['conflicting_identities'],1);self.assertEqual(len(d['rejected']),3)
    def test_equal_source_occurrences_keep_their_own_notes(self):
        d=R.read(page(row()+row().replace('Invented note.','Another invented note.')));self.assertEqual(len(d['records']),2);self.assertNotEqual(d['records'][0]['cells']['remarks'],d['records'][1]['cells']['remarks'])
    def test_deleted_and_hidden_rows_are_not_current_facts(self):
        d=R.read(page(row()+row(1,attrs='class="deleted"')+row(2,attrs='style="display:none"')));self.assertEqual(len(d['records']),1);self.assertEqual(d['stats']['deleted_rows'],2)
    def test_unknown_body_row_is_rejected_not_silently_context(self):
        d=R.read(page('<tr><td>Invented orphan</td></tr>'));self.assertEqual(d['rejected'][0]['reason'],'bad-identity')
    def test_unscoped_candidate_before_header_is_counted(self):
        text=page().replace('<table>','<table>'+row(1));d=R.read(text);self.assertEqual(d['rejected'][0]['reason'],'missing-header');self.assertEqual(len(d['records']),1)
    def test_unsupported_header_and_section_refuse(self):
        for text in (page().replace('Frequency (CH)','Unknown'),page().replace('ENR 4.1','ENR 4.4')):
            with self.assertRaises(Refusal):R.read(text)
    def test_extra_columns_refuse_the_row_and_keep_all_cells(self):
        d=R.read(page(row().replace('</tr>','<td>Extra</td></tr>')));self.assertFalse(d['records']);self.assertEqual(len(d['rejected'][0]['cells']),9)
    def test_long_cell_is_kept_through_4000_then_refused(self):
        text=page(row().replace('Invented note.','x'*4000));self.assertEqual(len(R.read(text)['records'][0]['cells']['remarks']),4000)
        with self.assertRaises(Refusal):R.read(text.replace('x'*4000,'x'*4001))
    def test_actual_2000_rows_and_one_more(self):
        text=''.join(row(i) for i in range(1998));self.assertEqual(R.read(page(text))['stats']['rows'],2000)
        with self.assertRaises(Refusal):R.read(page(text+row(1998)))
    def test_actual_input_bound_and_one_beyond(self):
        text=page();text=text.replace('</body>','<!--'+'x'*(R.MAX_CHARS-len(text)-7)+'--></body>');self.assertEqual(len(text),R.MAX_CHARS);self.assertEqual(len(R.read(text)['records']),1)
        with self.assertRaises(Refusal):R.read(text+' ')
    def test_exact_serialized_output_bound_and_one_below(self):
        text=page();d=R.read(text);size=len(encoded(d))
        with patch.object(R,'MAX_OUTPUT_CHARS',size):self.assertEqual(R.read(text),d)
        with patch.object(R,'MAX_OUTPUT_CHARS',size-1):
            with self.assertRaises(Refusal):R.read(text)
    def test_nested_or_unclosed_rows_duplicate_attributes_refuse(self):
        for text in (page().replace('</td><td>','<td>',1),page().replace('</tr>','',1),page().replace('id="NAV-VORDME-Z0000"','id="NAV-VORDME-Z0000" id="other"'),page().replace('</table>','')):
            with self.assertRaises(Refusal):R.read(text)
    def test_fragment_budget_does_not_silently_truncate(self):
        text=page(row().replace('Invented note.','<span>x</span>'*1999));self.assertEqual(len(R.read(text)['records'][0]['cells']['remarks']),1999)
        with self.assertRaises(Refusal):R.read(text.replace('<span>x</span>'*1999,'<span>x</span>'*2000))
    def test_static_invented_fixtures_have_references_and_no_rejects(self):
        folder=Path(__file__).parent/'fixtures/html_navaid_records';refs=json.loads((folder/'sources.json').read_text(encoding='utf-8'));self.assertEqual({r['fixture'] for r in refs},{'seven.html','eight.html','ten.html'})
        for row_ in refs:
            self.assertTrue(row_['reference'].startswith('Page inventée, sur le modèle de '));self.assertTrue(row_['reference'].endswith("Aucune valeur n'est réelle."));self.assertFalse(R.read((folder/row_['fixture']).read_text(encoding='utf-8'))['rejected'])
    def test_no_file_network_process_or_dynamic_execution(self):
        tree=ast.parse(Path(R.__file__).read_text(encoding='utf-8-sig'));self.assertFalse(any(isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id in ('open','eval','exec','compile','__import__') for n in ast.walk(tree)))

if __name__=='__main__':unittest.main()
