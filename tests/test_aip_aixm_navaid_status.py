"""Invented navaid status facts; positive/negative and actual resource limits."""
import ast,json,sys,unittest
from pathlib import Path
from unittest.mock import patch
sys.path[:0]=[str(Path(__file__).resolve().parents[1]/'tools'),str(Path(__file__).parent)]
import aip_aixm_navaid_status as R
import aip_aixm_navaid_components as C
from aip_fact_encoding import encoded
from aixm_navaid_status_fixtures import document,feature,value,note,status,sheet,authority

class StatusFacts(unittest.TestCase):
    def read(self,text=None,**args):return R.read(document(feature(extra=status()) if text is None else text),**args)
    def test_exact_envelope_record_status_and_sheet_contracts(self):
        d=self.read();self.assertEqual(set(d),{'records','rejected','stats','part'});r=d['records'][0];self.assertEqual(set(r),{'feature','uuid','snapshot','lifetime','availability','authorities','notes','unread','requiresReview'});a=r['availability'][0];self.assertEqual(set(a),{'id','operationalStatus','timesheets','notes'});self.assertEqual(set(a['timesheets'][0]),{'id','sourceValues'});self.assertEqual(tuple(a['timesheets'][0]['sourceValues']),R.SHEET_FIELDS);self.assertTrue(all(type(v)is int for v in d['stats'].values()))
    def test_literal_status_does_not_infer_current_service(self):
        r=self.read()['records'][0];self.assertEqual(r['availability'][0]['operationalStatus']['value'],'OPERATIONAL');self.assertTrue(r['requiresReview']);self.assertNotIn('available',r);self.assertNotIn('active',r)
    def test_all_eight_classes_have_typed_owners(self):
        d=self.read(''.join(feature(i,kind=kind,extra=status()) for i,kind in enumerate(C.FIELDS)));self.assertEqual(len(d['records']),8);self.assertFalse(d['rejected'])
    def test_schedules_keep_printed_cells_and_unknowns(self):
        cells=self.read()['records'][0]['availability'][0]['timesheets'][0]['sourceValues'];self.assertEqual(cells['startTime']['value'],'07:15');self.assertFalse(cells['startEvent']['present']);self.assertIsNone(cells['startEvent']['value'])
    def test_equal_midnight_never_becomes_h24(self):
        r=self.read(feature(extra=status(body=sheet(value('startTime','00:00')+value('endTime','00:00')))))['records'][0];cells=r['availability'][0]['timesheets'][0]['sourceValues'];self.assertEqual(cells['startTime']['value'],cells['endTime']['value']);self.assertFalse(cells['timeReference']['present']);self.assertNotIn('h24',r)
    def test_solar_and_notam_words_remain_uninterpreted_source_data(self):
        extra=status(body=sheet(value('startEvent','SR')+value('endEvent','SS')+value('startTimeRelativeEvent','-15')))+note('Invented NOTAM qualification.')
        r=self.read(feature(extra=extra))['records'][0];self.assertEqual(r['notes'][0]['texts'][0]['text'],'Invented NOTAM qualification.');self.assertNotIn('permission',r)
    def test_missing_availability_has_no_default_operational_status(self):
        r=self.read(feature())['records'][0];self.assertEqual(r['availability'],[]);self.assertEqual(r['notes'],[])
    def test_source_geometry_stays_with_unchanged_companion_reader(self):
        text=document(feature(position='52 11',extra=status()));r=R.read(text)['records'][0];p=C.read(text)['equipment'][0];self.assertEqual((p['position']['lat'],p['position']['lon']),(52,11));self.assertNotIn('position',r);self.assertIn('location',{v['field'] for v in r['unread']})
    def test_authority_is_an_unresolved_local_reference(self):
        a=self.read(feature(extra=authority()))['records'][0]['authorities'][0];self.assertEqual(a['organisation'],{'uuid':'99999999-9999-4999-8999-000000000001','title':'Invented authority'});self.assertNotIn('resolved',a)
    def test_bad_authority_rejects_only_its_owner(self):
        d=self.read(feature()+feature(1,extra=authority('https://invalid.example/authority')));self.assertEqual(len(d['records']),1);self.assertEqual(d['rejected'][0]['reason'],'bad-reference')
    def test_note_text_whitespace_and_upper_language_are_preserved(self):
        n=self.read(feature(extra=note('\n Invented\ttext.\n',lang='ENG')))['records'][0]['notes'][0];self.assertEqual(n['texts'][0]['lang'],'eng');self.assertEqual(n['texts'][0]['text'],'\n Invented\ttext.\n')
    def test_note_language_conflict_or_invalid_shape_rejects(self):
        for n in (note(lang='a'*40),note().replace('<a:LinguisticNote>','<a:LinguisticNote lang="deu">')):
            self.assertFalse(self.read(feature(extra=n))['records'])
    def test_unknown_nested_status_or_sheet_field_rejects_owner(self):
        for extra in (status(extra='<a:unknown/>'),status(body=sheet('<a:unknown/>'))):
            d=self.read(feature()+feature(1,extra=extra));self.assertEqual(len(d['records']),1);self.assertEqual(d['rejected'][0]['reason'],'unsupported-field')
    def test_duplicate_or_contradictory_scalar_is_not_selected(self):
        extra=status(body=sheet(value('day','MON')+value('day','TUE')));self.assertFalse(self.read(feature(extra=extra))['records'])
    def test_per_record_snapshot_preserves_unknown_timezone(self):
        d=self.read(feature()+feature(1,stamp='2030-01-04T00:00:00'));self.assertEqual(len(d['records']),2);self.assertIsNone(d['records'][1]['snapshot']['timezone'])
    def test_invalid_date_and_lifetime_are_local_rejections(self):
        from aixm_description_fixtures import lifetime
        for extra,stamp,reason in [('', '2030-01-03T24:00:00','bad-snapshot'),(lifetime(begin='invalid'),'2030-01-03T00:00:00Z','bad-lifetime')]:
            d=self.read(feature()+feature(1,extra=extra,stamp=stamp));self.assertEqual(len(d['records']),1);self.assertEqual(d['rejected'][0]['reason'],reason)
    def test_actual_status_32_and_one_over(self):
        self.assertEqual(len(self.read(feature(extra=status(body='')*32))['records'][0]['availability']),32);self.assertEqual(self.read(feature(extra=status(body='')*33))['rejected'][0]['reason'],'resource-limit')
    def test_actual_sheets_32_and_one_over(self):
        self.assertEqual(len(self.read(feature(extra=status(body=sheet('')*32)))['records'][0]['availability'][0]['timesheets']),32);self.assertFalse(self.read(feature(extra=status(body=sheet('')*33)))['records'])
    def test_actual_authorities_32_and_one_over(self):
        self.assertEqual(len(self.read(feature(extra=authority()*32))['records'][0]['authorities']),32);self.assertFalse(self.read(feature(extra=authority()*33))['records'])
    def test_actual_notes_64_and_one_over(self):
        self.assertEqual(len(self.read(feature(extra=note('x')*64))['records'][0]['notes']),64);self.assertFalse(self.read(feature(extra=note('x')*65))['records'])
    def test_actual_translations_16_and_one_over(self):
        text=note('x');a=text.index('<a:translatedNote>');b=text.index('</a:translatedNote>')+len('</a:translatedNote>');piece=text[a:b]
        self.assertEqual(len(self.read(feature(extra=text[:a]+piece*16+text[b:]))['records'][0]['notes'][0]['texts']),16);self.assertFalse(self.read(feature(extra=text[:a]+piece*17+text[b:]))['records'])
    def test_actual_2048_statuses_and_one_over(self):
        text=''.join(feature(i,extra=status(body='')*32) for i in range(64));self.assertEqual(self.read(text)['stats']['statuses_examined'],2048);d=self.read(text+feature(65,extra=status(body='')));self.assertEqual(len(d['records']),64);self.assertEqual(d['rejected'][0]['reason'],'resource-limit')
    def test_actual_4096_sheets_and_one_over(self):
        prefix=''.join(feature(i,extra=status(body=sheet('')*32)) for i in range(127));self.assertEqual(self.read(prefix+feature(127,extra=status(body=sheet('')*32)))['stats']['sheets_examined'],4096);d=self.read(prefix+feature(127,extra=status(body=sheet('')*32)+status(body=sheet(''))));self.assertEqual(len(d['records']),127);self.assertEqual(d['rejected'][0]['reason'],'resource-limit')
    def test_actual_2048_notes_and_one_over(self):
        prefix=''.join(feature(i,extra=note('x')*16) for i in range(127));self.assertEqual(self.read(prefix+feature(127,extra=note('x')*16))['stats']['notes_examined'],2048);self.assertEqual(len(self.read(prefix+feature(127,extra=note('x')*17))['records']),127)
    def test_actual_4096_translations_and_one_over(self):
        n=note('x');a=n.index('<a:translatedNote>');b=n.index('</a:translatedNote>')+len('</a:translatedNote>');pair=n[:a]+n[a:b]*2+n[b:];triple=n[:a]+n[a:b]*3+n[b:];prefix=''.join(feature(i,extra=pair*16) for i in range(127));self.assertEqual(self.read(prefix+feature(127,extra=pair*16))['stats']['translations_examined'],4096);self.assertEqual(len(self.read(prefix+feature(127,extra=pair*15+triple))['records']),127)
    def test_actual_65536_scalar_slots_and_one_beyond(self):
        n=note('x');a=n.index('<a:translatedNote>');b=n.index('</a:translatedNote>')+len('</a:translatedNote>');n=n[:a]+n[a:b]*2+n[b:]
        def message(extra=False):
            return ''.join(feature(i,extra=''.join(status(body=sheet('')*2,extra=n if i*16+j<512 else note('x') if extra and i*16+j==512 else '') for j in range(16))) for i in range(128))
        d=self.read(message());self.assertEqual(d['stats']['scalar_slots_examined'],65536);self.assertEqual(len(d['records']),128);d=self.read(message(True));self.assertEqual(d['rejected'][-1]['reason'],'resource-limit')
    def test_part_actual_128_then_one_more_and_all_uuids_recovered(self):
        text=''.join(feature(i) for i in range(129));a=self.read(text);b=self.read(text,offset=a['part']['nextOffset']);self.assertEqual(len(a['records']),128);self.assertEqual(len(b['records']),1);self.assertIsNone(b['part']['nextOffset'])
        with self.assertRaises(ValueError):self.read(text,limit=129)
    def test_duplicate_outside_part_poisoning_and_trailing_xml(self):
        d=self.read(feature()+feature(),limit=1);self.assertFalse(d['records']);self.assertEqual(d['rejected'][0]['reason'],'duplicate-uuid')
        with self.assertRaises(ValueError):R.read(document(feature())+'<broken',limit=1)
    def test_bad_window_and_unsupported_only_messages_refuse(self):
        for kwargs in ({'offset':True},{'limit':0},{'limit':129},{'offset':2}):
            with self.assertRaises(ValueError):self.read(feature(),**kwargs)
        with self.assertRaises(ValueError):self.read('<m:hasMember><a:Other/></m:hasMember>')
    def test_actual_20000_members_and_one_over(self):
        other='<m:hasMember><a:Other/></m:hasMember>';self.assertEqual(self.read(feature()+other*19999)['stats']['features'],20000)
        with self.assertRaises(ValueError):self.read(feature()+other*20000)
    def test_input_32_million_and_one_over(self):
        text=document(feature());text=text.replace('</m:AIXMBasicMessage>','<!--'+'x'*(R.MAX_CHARS-len(text)-7)+'--></m:AIXMBasicMessage>');self.assertEqual(len(text),R.MAX_CHARS);self.assertEqual(len(R.read(text)['records']),1)
        with self.assertRaises(ValueError):R.read(text+' ')
    def test_text_and_scalar_actual_limits(self):
        self.assertEqual(self.read(feature(extra=note('x'*4000)))['records'][0]['notes'][0]['texts'][0]['text'],'x'*4000)
        with self.assertRaises(ValueError):self.read(feature(extra=note('x'*4001)))
        self.assertEqual(self.read(feature(extra=status(body=sheet(value('day','x'*128)))))['records'][0]['availability'][0]['timesheets'][0]['sourceValues']['day']['value'],'x'*128);self.assertFalse(self.read(feature(extra=status(body=sheet(value('day','x'*129)))))['records'])
    def test_exact_output_and_retained_storage_limits(self):
        text=document(feature(extra=status()+note()));d=R.read(text);size=len(encoded(d))
        for key in ('MAX_FACT_CHARS','MAX_OUTPUT_CHARS'):
            with patch.object(R,key,size):self.assertEqual(R.read(text),d)
            with patch.object(R,key,size-1):
                with self.assertRaises(ValueError):R.read(text)
    def test_invented_static_fixtures_have_their_source_references(self):
        folder=Path(__file__).parent/'fixtures/aixm_navaid_status';refs=json.loads((folder/'sources.json').read_text(encoding='utf-8'));self.assertEqual({r['fixture'] for r in refs},{'status.xml','unknown.xml'})
        for row in refs:
            self.assertTrue(row['reference'].startswith('Page inventée, sur le modèle de '));self.assertTrue(row['reference'].endswith("Aucune valeur n'est réelle."));self.assertFalse(R.read((folder/row['fixture']).read_text(encoding='utf-8'))['rejected'])
    def test_both_versions_and_no_io_or_dynamic_execution(self):
        for version in ('5.1','5.1.1'):self.assertEqual(len(R.read(document(feature(),version=version))['records']),1)
        tree=ast.parse(Path(R.__file__).read_text(encoding='utf-8-sig'));self.assertFalse(any(isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id in ('open','eval','exec','compile','__import__') for n in ast.walk(tree)))

if __name__=='__main__':unittest.main()
