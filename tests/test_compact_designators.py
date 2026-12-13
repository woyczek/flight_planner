"""Canonical compact points: invented positions, datums, conflicts and limits."""
import ast,copy,json,sys,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'tools'),str(ROOT/'tests')]
from aip import compact_designator_cells as C
from aip.readers import compact_designators as R
from aip.common import Refusal,convert
from aip.sets import Rule
from aip_fact_encoding import encoded
from designator_fixtures import PROFILE,page,name


def read(texts=None,profile=None):return R.read(texts or [page()],profile or PROFILE)


class CompactPoints(unittest.TestCase):
    def test_symbolic_positions_with_punctuation_are_never_silent_notes(self):
        for name in ['QAAAB,','QAAAB;','QAAAB:','QAAAB.','QAAAB)','QAAAB*','(QAAAB)','[QAAAB]']:
            for coords in ['23°00\'00"N 030°00\'00"E','N23°00\'00" E030°00\'00"']:
                with self.subTest(name=name,coords=coords),self.assertRaises(Refusal):C.read([page(['ZENAA 230000S 0450000W',name+' '+coords])],PROFILE)
    def test_semicolon_and_wrapped_datum_cannot_use_profile_default(self):
        for line in ['Datum; ED50','Datum;\nED50','Datum=ED50','Datum, ED50','Datum:\nED50']:
            with self.subTest(line=line),self.assertRaises(Refusal):read([page().replace('Name-code designator for significant points','Name-code designator for significant points')+'\n'+line])
        self.assertEqual(len(read([page()+'\nDatum; WGS84'])['points']),2)

    def test_exact_canonical_shape_and_invented_position(self):
        v=read();self.assertEqual(set(v),{'points','segments','extra','stats'});self.assertEqual(v['segments'],[]);self.assertEqual(v['extra'],[]);p=v['points'][0];self.assertEqual(set(p),{'id','lat','lon','remarks'});self.assertEqual((p['id'],p['lat'],p['lon']),('ZENAA',-23.000034,-45.000158));self.assertTrue(all(type(x) is int for x in v['stats'].values()))
    def test_all_three_column_forms_top_or_bottom(self):
        for style in ['five','four','short']:
            for after in [False,True]:self.assertEqual(len(read([page(style=style,header_after=after,wef=style=='short')])['points']),2)
    def test_raw_contract_and_complete_source_accounting(self):
        source=page();v=C.read([source],PROFILE);self.assertEqual(set(v),{'identification','rows','context','printedDatum','stats'});self.assertEqual(set(v['rows'][0]),{'id','latitude','longitude','marker','notes','source','page'});lines=[r['line'] for r in v['context']]+[r['line'] for p in v['rows'] for r in p['source']];self.assertEqual(sorted(lines),list(range(1,len(source.splitlines())+1)))
    def test_context_foreign_marker_and_conditions_are_kept(self):
        p=read()['points'][0];self.assertIn('*ZZ',p['remarks']);self.assertIn('model usage retained',p['remarks']);self.assertIn('model contextual note',p['remarks']);self.assertIn('GEN 2.1 3.1 model reference',p['remarks']);self.assertNotIn('available',p)
    def test_points_referencing_an_aip_are_not_ownership_metadata(self):
        text=page(['ZENAA 230000S 0450000W See AIP Other State'],style='short');self.assertEqual(read([text])['points'][0]['id'],'ZENAA')
    def test_missing_datum_keeps_every_position_unknown(self):
        p=copy.deepcopy(PROFILE);p['layout'].pop('coordinateDatum');p['layout'].pop('datumReference');v=read(profile=p);self.assertEqual(v['points'],[]);self.assertEqual(v['stats']['unpositioned'],2)
    def test_printed_datum_is_accepted_without_profile_fact(self):
        p=copy.deepcopy(PROFILE);p['layout'].pop('coordinateDatum');p['layout'].pop('datumReference');self.assertEqual(len(read([page(datum='WGS84')],p)['points']),2)
    def test_missing_reference_unknown_or_contradictory_datum_refuses(self):
        for update in [{'coordinateDatum':'ED50'},{'coordinateDatum':'unknown'},{'datumReference':None}]:
            p=copy.deepcopy(PROFILE);p['layout'].update(update)
            with self.assertRaises(Refusal):read(profile=p)
        with self.assertRaises(Refusal):read([page(datum='ED50')])
    def test_dms_comma_and_four_decimals_are_numeric_not_guessed(self):
        v=read([page(['ZENAA 230000,1234S 0450000,5678W'])]);self.assertEqual(v['points'][0]['lat'],-23.000034)
    def test_invalid_ranges_hemisphere_precision_and_bounds_refuse(self):
        for value in ['236000S 0450000W','230060S 0450000W','900001N 1800000E','230000.12345S 0450000W','230000E 0450000W','230000S 1810000W']:
            with self.assertRaises(Refusal):read([page(['ZENAA '+value])])
        p=copy.deepcopy(PROFILE);p['layout']['bounds']=[40,50,0,20]
        with self.assertRaises(Refusal):read(profile=p)
    def test_exact_poles_and_hemispheres(self):
        v=read([page(['ZENAA 900000N 1800000W'])]);self.assertEqual((v['points'][0]['lat'],v['points'][0]['lon']),(90,-180))
    def test_coordinate_wrap_two_and_three_lines(self):
        for body,count in [(['ZENAA 230000S','0450000W note'],1),(['ZENAA','230000S','0450000W'],1)]:
            v=read([page(body)]);self.assertEqual(len(v['points']),1);self.assertEqual(v['stats']['wrapped_coordinates'],count)
    def test_a_damaged_point_cannot_borrow_the_next_coordinates(self):
        for body in [['ZENA 230000S 0450000W','ZENAB 230000S 0450000W'],['ZENAA 230000S','ZENAB 230100S 0450000W']]:
            with self.assertRaises(Refusal):read([page(body)])
    def test_conflicting_positions_drop_the_identity_even_after_a_third_match(self):
        text=page(['ZENAA 230000S 0450000W','ZENAA 230100S 0450000W','ZENAA 230000S 0450000W','ZENAB 230000S 0450000W']);v=read([text]);self.assertEqual([p['id'] for p in v['points']],['ZENAB']);self.assertEqual(v['stats']['conflicting_points'],1)
    def test_sub_rounding_coordinate_contradiction_is_still_a_conflict(self):
        v=read([page(['ZENAA 230000.0000S 0450000W','ZENAA 230000.0001S 0450000W'])]);self.assertEqual(v['points'],[]);self.assertEqual(v['stats']['conflicting_points'],1)
    def test_identical_numeric_occurrences_keep_both_notes(self):
        v=read([page(['ZENAA 230000S 0450000W first model note','ZENAA 230000.0000S 0450000W second model note'])]);self.assertEqual(len(v['points']),1);self.assertIn('first model note',v['points'][0]['remarks']);self.assertIn('second model note',v['points'][0]['remarks'])
    def test_common_conversion_returns_geojson_without_writing(self):
        v=convert(R,PROFILE,Rule(PROFILE),[page()],'2030-06-07');self.assertTrue(v);self.assertEqual(v[0]['type'],'FeatureCollection');self.assertEqual(v[1:3],(2,0))
    def test_no_mutation_and_no_source_id_dispatch(self):
        text=[page()];saved=copy.deepcopy(text);p=copy.deepcopy(PROFILE);p.update(id='another',zone='zz',reader='unregistered');self.assertEqual(read(text,p),read());self.assertEqual(text,saved)
    def test_metadata_only_back_is_preserved_without_nil(self):
        blank='ENR 4.4 - 2\nWEF 06 JUN 2030 AIP LOCAL / MODEL COUNTRY\n017/2030 © MODEL AIS';v=read([page(),blank]);self.assertEqual(v['stats']['metadata_only_pages'],1);self.assertNotIn('routeSections',R.identify([page(),blank],PROFILE))
        with self.assertRaises(Refusal):read([page(),blank+'\nunknown body'])
    def test_ownership_prefix_wrong_sequence_and_missing_headers_refuse(self):
        for source in [page().replace('AIP MODEL COUNTRY','AIP MODEL COUNTRY EXTRA'),page().replace('MODEL AIS','OTHER AIS'),page().replace('ENR 4.4-1','ENR 4.4-2'),page().replace('1 2 3 4 5','1 2 3 4 6')]:
            with self.assertRaises(Refusal):read([source])
    def test_actual_10000_rows_and_10001(self):
        source=[page([name(i)+' 230000S 0450000W' for i in range(start,start+5000)],number=start//5000+1,style='short') for start in [0,5000]];self.assertEqual(len(read(source)['points']),10000)
        source[-1]=source[-1].replace('6 JUN 30',name(10000)+' 230000S 0450000W\n6 JUN 30')
        with self.assertRaises(Refusal):read(source)
    def test_actual_note_16000_and_16001(self):
        body=['ZENAA 230000S 0450000W']+['x'*399]*39+['x'*400];text=page(body);self.assertEqual(C.read([text],PROFILE)['stats']['note_lines'],40);self.assertEqual(len(read([text])['points']),1);body[1]+='x'
        with self.assertRaises(Refusal):read([page(body)])
    def test_200_pages_and_one_more(self):
        source=[page(number=i) for i in range(1,201)];self.assertEqual(read(source)['stats']['pages'],200);source.append(page(number=201))
        with self.assertRaises(Refusal):read(source)
    def test_raw_line_400_and_401_and_controls(self):
        source=page(['ZENAA 230000S 0450000W','x'*400]);self.assertTrue(read([source])['points'])
        for text in [source.replace('x'*400,'x'*401),source.replace('x'*400,'x\u200b')]:
            with self.assertRaises(Refusal):read([text])
    def test_bad_types_do_not_escape_refusal(self):
        for text in [None,{},[None],[]]:
            with self.assertRaises(Refusal):R.read(text,PROFILE)
        with self.assertRaises(Refusal):R.read([page()],None)
    def test_exact_serialized_raw_and_canonical_bounds(self):
        for module in [C,R]:
            v=module.read([page()],PROFILE);n=len(encoded(v))
            with patch.object(module,'MAX_OUTPUT_CHARS',n):self.assertEqual(module.read([page()],PROFILE),v)
            with patch.object(module,'MAX_OUTPUT_CHARS',n-1):
                with self.assertRaises(Refusal):module.read([page()],PROFILE)
    def test_whole_document_datum_contradiction_is_not_overridden(self):
        text=page(datum='ED50').replace('Coordinates','Coordinates (WGS84)')
        with self.assertRaises(Refusal):read([text])
    def test_reader_has_no_io_or_dynamic_code(self):
        for name in ['tools/aip/compact_designator_cells.py','tools/aip/readers/compact_designators.py']:
            tree=ast.parse((ROOT/name).read_text(encoding='utf-8'));self.assertFalse(any(isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id in ('open','eval','exec','compile','__import__') for n in ast.walk(tree)))

    def test_publisher_suffix_cannot_swallow_following_point_rows(self):
        source=[page(style='short'),page(number=2,style='short').replace('MODEL AIS','MODEL AIS, model subsidiary')];raw=C.read(source,PROFILE);self.assertEqual(raw['stats']['rows'],4);self.assertEqual(read(source)['stats']['duplicates'],2)
    def test_actual_eight_million_input_chars_and_one_more(self):
        source=[page(number=i,style='short') for i in range(1,201)];remaining=C.MAX_CHARS-sum(map(len,source))
        for i in range(len(source)):
            pieces=[]
            for _ in range(100):
                if not remaining:break
                n=min(400,remaining-1);pieces.append(' '*n);remaining-=n+1
            source[i]='\n'.join(pieces)+('\n' if pieces else '')+source[i]
        self.assertEqual(remaining,0);self.assertEqual(sum(map(len,source)),8000000);self.assertEqual(C.read(source,PROFILE)['stats']['rows'],400)
        source[-1]='\n'+source[-1]
        with self.assertRaises(Refusal):C.read(source,PROFILE)
    def test_actual_30000_raw_lines_and_one_more(self):
        source=[page(number=i,style='short') for i in range(1,201)];n=C.MAX_LINES-sum(len(t.splitlines()) for t in source);source[0]='\n'*n+source[0];self.assertEqual(sum(len(t.splitlines()) for t in source),30000);self.assertTrue(C.read(source,PROFILE)['rows']);source[0]='\n'+source[0]
        with self.assertRaises(Refusal):C.read(source,PROFILE)
    def test_actual_200000_page_chars_and_one_more(self):
        text=page(style='short');remaining=200000-len(text);pieces=[]
        while remaining:
            n=min(400,remaining-1);pieces.append(' '*n);remaining-=n+1
        text='\n'.join(pieces)+'\n'+text;self.assertEqual(len(text),200000);self.assertEqual(len(read([text])['points']),2)
        with self.assertRaises(Refusal):read(['\n'+text])
    def test_invalid_bounds_and_very_large_integers_refuse(self):
        for bounds in [[True,90,-180,180],[0,10**400,-180,180],[-90,90,180,-180]]:
            p=copy.deepcopy(PROFILE);p['layout']['bounds']=bounds
            with self.assertRaises(Refusal):read(profile=p)
    def test_short_wef_reverse_amendment_and_one_digit_day(self):
        text=page(style='short',wef=True).replace('WEF 06 JUN 2030','WEF 6 JUN 2030').replace('© MODEL AIS 017/2030','017/2030 © MODEL AIS');self.assertEqual(R.identify([text],PROFILE)['latest'],{'date':'2030-06-06','amdt':'017/2030'})
    def test_invalid_or_multiple_amendments_and_date_refuse(self):
        for source in [page().replace('6 JUN 30','31 FEB 30'),page()+'\n6 JUN 30',page().replace('17/30','unread')]:
            with self.assertRaises(Refusal):read([source])
    def test_source_rows_and_context_remain_in_source_order(self):
        raw=C.read([page()],PROFILE);self.assertEqual([r['line'] for r in raw['context']],sorted(r['line'] for r in raw['context']))

    def test_printed_datum_on_a_later_page_cannot_be_overridden(self):
        with self.assertRaises(Refusal):read([page(datum='WGS84'),page(number=2,datum='ED50')])
    def test_unknown_datum_declaration_refuses_despite_profile_wgs84(self):
        for datum in ['NAD83','unknown','WGS 85']:
            with self.assertRaises(Refusal):read([page(datum=datum)])
    def test_lowercase_or_malformed_point_is_a_barrier_before_or_after_valid_rows(self):
        for body in [['zenaa 230000S 0450000W','ZENAB 230100S 0450000W'],['ZENAA 230000S 0450000W','zenab 230100S 0450000W']]:
            with self.assertRaises(Refusal):read([page(body)])
    def test_invented_fixture_files_and_references(self):
        folder=ROOT/'tests/fixtures/aip_compact_designators';d=json.loads((folder/'layouts.json').read_text(encoding='utf-8'));self.assertEqual(json.loads((folder/'sources.json').read_text(encoding='utf-8'))[0]['fixture'],'layouts.json')
        for source in d['pages'].values():self.assertEqual(len(R.read([source],d['profile'])['points']),2)

    def test_orphan_page_continuation_does_not_become_global_usage(self):
        second=page(['model prior-point continuation','ZENCC 230000S 0450000W'],number=2,style='short')
        with self.assertRaises(Refusal):read([page(),second])
    def test_metadata_only_first_page_is_not_a_point_inventory(self):
        with self.assertRaises(Refusal):read(['AIP MODEL COUNTRY\nMODEL AIS\nENR 4.4-1\n6 JUN 30\nAIRAC AIP AMDT 17/30'])

    def test_c1_controls_cannot_split_a_coordinate_or_ownership_line(self):
        for c in ['\u0080','\u0085','\u009f']:
            with self.assertRaises(Refusal):read([page().replace('230100S ', '230100S'+c)])

if __name__=='__main__':unittest.main()
