"""Invented ENR point tables, bounded family layout facts, and common conversion."""
import copy,json,sys,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'tools'))
from aip.readers import compact_point_notes as C,spaced_designators as S
from aip import point_context as P,spaced_point_cells as RAW,common,sets,schema
F=ROOT/'tests/fixtures/aip_point_completion'
def data(style='compact'):return json.loads((F/(style+'.json')).read_text(encoding='utf-8'))
def read(d,r=C):return r.read(d['texts'],d['profile'])
def ident(n):
    out=''
    for i in range(5):out=chr(65+n%26)+out;n//=26
    return out

def page(n,rows,first=True):
    d=data();header=d['texts'][0].split('1. IFR Significant Points\n')[1].split('ABCDE ')[0]
    return '\n'.join(['AIP XLAND','Model AIS','ENR 4.4 - '+str(n)]+(['ENR 4.4 Name-Code Designators for Significant Points','1. IFR Significant Points'] if n==1 else [])+[header.rstrip()]+rows+['02 JAN 30','AIRAC AMDT 01/30'])

class CompactPoints(unittest.TestCase):
    def test_exact_pure_shape_and_common_conversion(self):
        d=data();before=copy.deepcopy(d);v=read(d);self.assertEqual(d,before);self.assertEqual(set(v),{'points','segments','extra','stats'});self.assertEqual((v['segments'],v['extra']),([],[]));g,np,ns,info,dates=common.convert(C,d['profile'],sets.Rule(d['profile']),d['texts'],'2030-01-03');self.assertEqual((np,ns),(3,0));self.assertEqual(g['features'][0]['geometry']['coordinates'],[10,45]);self.assertEqual(g['features'][0]['properties']['remarks'],v['points'][0]['remarks']);self.assertTrue(all(type(x) is int for x in v['stats'].values()))
    def test_exact_identity_shape(self):
        d=data();v=C.identify(d['texts'],d['profile']);self.assertEqual(set(v),{'part','pages','amendments','latest'});self.assertEqual(v['part'],'4.4');self.assertEqual(v['latest'],{'date':'2030-01-02','amdt':'001/2030'})
    def test_wrapped_routes_roles_and_conditions_are_remarks(self):
        v=read(data());self.assertEqual(v['points'][0]['remarks'],'Z800 (EXI) Only available for invented local traffic.\nConditional use is retained here.');self.assertEqual(v['points'][1]['remarks'],'Z800, Z801,\nZ802 (I)');self.assertTrue(all('fraRelevance' not in p for p in v['points']))
    def test_no_datum_means_no_position_and_explicit_counter(self):
        d=data();del d['profile']['layout']['coordinateDatum'];del d['profile']['layout']['datumReference'];v=read(d);self.assertEqual(v['points'],[]);self.assertEqual(v['stats']['unpositioned'],3)
        with self.assertRaises(common.Refusal) as e:common.convert(C,d['profile'],sets.Rule(d['profile']),d['texts'],'2030-01-03')
        self.assertEqual(e.exception.reason,'no-points')
    def test_printed_document_datum_is_a_fact_not_a_note(self):
        d=data();del d['profile']['layout']['coordinateDatum'];del d['profile']['layout']['datumReference'];d['texts'][0]=d['texts'][0].replace('1. IFR Significant Points\n','1. IFR Significant Points\nDatum WGS84\n');self.assertEqual(len(read(d)['points']),3)
    def test_datum_in_point_remark_does_not_establish_a_position(self):
        d=data();d['profile']['layout'].pop('coordinateDatum');d['profile']['layout'].pop('datumReference');d['texts'][0]=d['texts'][0].replace('Conditional use is retained here.','Datum WGS84');self.assertEqual(read(d)['stats']['unpositioned'],3)
    def test_vfr_subsection_is_counted_not_misclassified_as_ifr(self):
        d=data();d['texts'].append(json.loads((F/'vfr-subsection.json').read_text(encoding='utf-8'))['text']);v=read(d);self.assertEqual(len(v['points']),3);self.assertEqual(v['stats']['unread_vfr_pages'],1)
    def test_vfr_wrong_heading_or_ifr_afterwards_refuses(self):
        for mutate in [lambda d:d['texts'][-1].replace('AD REP PSN','unknown headings'),lambda d:d['texts'][-1]+'\n']:
            d=data();d['texts'].append(json.loads((F/'vfr-subsection.json').read_text(encoding='utf-8'))['text']);d['texts'][-1]=mutate(d)
            if 'unknown' not in d['texts'][-1]:d['texts'].append(d['texts'][1].replace(' - 2',' - 4'))
            with self.assertRaises(common.Refusal):read(d)
    def test_no_orphan_note_is_borrowed_from_previous_page(self):
        d=data();d['texts'][1]=d['texts'][1].replace('KLMNO','Continuation without own point\nKLMNO')
        with self.assertRaises(common.Refusal):read(d)
    def test_unread_point_row_does_not_become_a_note(self):
        for old,new in [('450000N','450000Q'),('ABCDE 450000N','ABC12 450000N'),('ABCDE 450000N','ABCDE 450000N*')]:
            d=data();d['texts'][0]=d['texts'][0].replace(old,new)
            with self.assertRaises(common.Refusal):read(d)
    def test_invalid_or_outside_dms_refuses(self):
        for value in ['456000N','450060N','900001N','550000N']:
            d=data();d['texts'][0]=d['texts'][0].replace('450000N',value)
            with self.assertRaises(common.Refusal):read(d)
    def test_duplicate_identity_refuses_whole_reading(self):
        d=data();d['texts'][1]=d['texts'][1].replace('KLMNO','ABCDE')
        with self.assertRaises(common.Refusal):read(d)
    def test_missing_repeated_heading_and_unknown_extra_heading_refuse(self):
        d=data();d['texts'][1]=d['texts'][1].replace('Remarks / Usage','Usage unknown')
        with self.assertRaises(common.Refusal):read(d)
    def test_ownership_section_page_and_title_must_match(self):
        for old,new in [('XLAND','XLANDMORE'),('Model AIS','Other AIS'),('ENR 4.4 - 1','ENR 4.4 - 2'),('ENR 4.4 Name-Code','ENR 3.2 Name-Code')]:
            d=data();d['texts'][0]=d['texts'][0].replace(old,new)
            with self.assertRaises(common.Refusal):read(d)
    def test_missing_invalid_or_duplicate_date_amendment_refuse(self):
        for old,new in [('02 JAN 30','32 JAN 30'),('AIRAC AMDT 01/30','unread amendment'),('02 JAN 30','02 JAN 30\n03 JAN 30'),('AIRAC AMDT 01/30','AIRAC AMDT 01/30\nAIRAC AMDT 02/30')]:
            d=data();d['texts'][0]=d['texts'][0].replace(old,new)
            with self.assertRaises(common.Refusal):read(d)
    def test_no_state_id_dispatch(self):
        d=data();before=read(d);d['profile'].update(country='YLAND',publisher='Different AIS',id='other');d['texts']=[t.replace('XLAND','YLAND').replace('Model AIS','Different AIS') for t in d['texts']];self.assertEqual(read(d),before)
    def test_bad_profile_and_input_types_refuse_closed(self):
        for profile in [None,{}, {'layout':{}}, {'layout':{'bounds':[0,10**400,0,20]}}]:
            with self.assertRaises(common.Refusal):C.read(data()['texts'],profile)
        for texts in [None,[],[None],{}]:
            with self.assertRaises(common.Refusal):C.read(texts,data()['profile'])
    def test_metadata_exact_serialized_limit(self):
        d=data();v=C.identify(d['texts'],d['profile']);n=len(C.dump(v))
        with patch.object(C,'MAX_META_CHARS',n):self.assertEqual(C.identify(d['texts'],d['profile']),v)
        with patch.object(C,'MAX_META_CHARS',n-1):
            with self.assertRaises(common.Refusal):C.identify(d['texts'],d['profile'])
    def test_output_exact_serialized_limit(self):
        d=data();v=read(d);n=len(C.dump(v))
        with patch.object(C,'MAX_OUTPUT_CHARS',n):self.assertEqual(read(d),v)
        with patch.object(C,'MAX_OUTPUT_CHARS',n-1):
            with self.assertRaises(common.Refusal):read(d)
    def test_actual_page_char_limit_and_one_over(self):
        d=data();t=d['texts'][0];n=200000-len(t);d['texts'][0]=t+' \n'*(n//2)+' '*(n%2);self.assertEqual(len(read(d)['points']),3);d['texts'][0]+=' '
        with self.assertRaises(common.Refusal):read(d)
    def test_actual_page_count_and_one_over(self):
        d=data();d['texts']=[page(n,[ident(n)+' 450000N 0100000E']) for n in range(1,201)];self.assertEqual(len(read(d)['points']),200);d['texts'].append(page(201,['XXXXX 450000N 0100000E']))
        with self.assertRaises(common.Refusal):read(d)
    def test_actual_row_count_and_one_over(self):
        d=data();rows=[ident(i)+' 450000N 0100000E' for i in range(C.MAX_ROWS)];d['texts']=[page(i//500+1,rows[i:i+500]) for i in range(0,len(rows),500)];self.assertEqual(len(read(d)['points']),C.MAX_ROWS);d['texts'][-1]=d['texts'][-1].replace('02 JAN 30',ident(C.MAX_ROWS)+' 450000N 0100000E\n02 JAN 30')
        with self.assertRaises(common.Refusal):read(d)
    def test_actual_note_limit_and_one_over(self):
        d=data();parts=['x'*400]+['x'*399]*39;self.assertEqual(len('\n'.join(parts)),C.MAX_NOTE_CHARS);d['texts']=[page(1,['ABCDE 450000N 0100000E']+parts)];self.assertEqual(len(read(d)['points'][0]['remarks']),C.MAX_NOTE_CHARS);parts[1]+='x';d['texts']=[page(1,['ABCDE 450000N 0100000E']+parts)]
        with self.assertRaises(common.Refusal):read(d)
    def test_overlong_line_is_not_silently_discarded(self):
        d=data();d['texts'][0]+='\n'+'x'*401
        with self.assertRaises(common.Refusal):read(d)
    def test_empty_ifr_table_produces_no_invented_point(self):
        d=data();d['texts']=[page(1,[])]
        with self.assertRaises(common.Refusal) as e:read(d)
        self.assertEqual(e.exception.reason,'no-points')
    def test_actual_total_text_bound(self):
        d=data();d['texts']=[]
        for k,size in enumerate([200000]*39+[199000,1000],1):
            t=page(k,[ident(k)+' 450000N 0100000E']);n=size-len(t);self.assertGreaterEqual(n,0);d['texts'].append(t+' \n'*(n//2)+' '*(n%2))
        self.assertEqual(sum(map(len,d['texts'])),C.MAX_CHARS);self.assertEqual(len(read(d)['points']),41);d['texts'][-1]+=' '
        with self.assertRaises(common.Refusal):read(d)

    def test_actual_serialized_output_bound_and_one_over(self):
        d=data();rows=[ident(i)+' 450000N 0100000E' for i in range(C.MAX_ROWS)];d['texts']=[page(i//500+1,rows[i:i+500]) for i in range(0,len(rows),500)];base=read(d);budget=C.MAX_OUTPUT_CHARS-len(C.dump(base))-(len(str(C.MAX_ROWS))-1);q,rem=divmod(budget,C.MAX_ROWS);self.assertLess(q+30,400);rows=[row+' '+'x'*(q+(i<rem)) for i,row in enumerate(rows)];d['texts']=[page(i//500+1,rows[i:i+500]) for i in range(0,len(rows),500)];self.assertEqual(len(C.dump(read(d))),C.MAX_OUTPUT_CHARS);d['texts'][0]=d['texts'][0].replace(rows[0],rows[0]+'x',1)
        with self.assertRaises(common.Refusal) as e:read(d)
        self.assertEqual(e.exception.reason,'too-many-objects')
    def test_unqualified_output_bound_still_applies_to_counters(self):
        d=data();d['profile']['layout'].pop('coordinateDatum');d['profile']['layout'].pop('datumReference');v=read(d);n=len(C.dump(v))
        with patch.object(C,'MAX_OUTPUT_CHARS',n):self.assertEqual(read(d),v)
        with patch.object(C,'MAX_OUTPUT_CHARS',n-1):
            with self.assertRaises(common.Refusal):read(d)

    def test_a_point_note_cannot_substitute_for_missing_publication_date(self):
        d=data();d['texts'][0]=d['texts'][0].replace('Conditional use is retained here.','01 JAN 30').replace('02 JAN 30','unread footer date')
        with self.assertRaises(common.Refusal) as e:read(d)
        self.assertEqual(e.exception.reason,'no-amendment')
    def test_missing_identifier_coordinate_separator_refuses(self):
        d=data();d['texts'][0]=d['texts'][0].replace('FGHIJ 450100N','FGHIJ450100N')
        with self.assertRaises(common.Refusal):read(d)

class DatumContext(unittest.TestCase):
    def test_profile_fact_is_bounded_and_referenced(self):
        d=data();self.assertEqual(P.datum(d['profile'])[0],'WGS84')
        for value,ref in [('WGS84',None),('WGS84',''),('WGS84','x'*121),('WGS84','GEN\n2.1'),('ED50','GEN 2.1'),('ETRF89','GEN 2.1'),(None,'GEN 2.1')]:
            p=copy.deepcopy(d['profile']);p['layout'].update(coordinateDatum=value,datumReference=ref)
            with self.assertRaises(common.Refusal):P.datum(p)
    def test_printed_conflict_is_never_overridden(self):
        p=data()['profile']
        with self.assertRaises(common.Refusal):P.datum(p,'ED50')
    def test_bounds_numeric_range_precedes_finite_conversion(self):
        for box in [[0,10**400,0,20],[0,float('nan'),0,20],[True,10,0,20],[50,40,0,20],[-90,90,-181,180]]:
            p=data()['profile'];p['layout']['bounds']=box
            with self.assertRaises(common.Refusal):P.bounds(p)
    def test_whole_schema_accepts_only_short_layout_facts(self):
        p=data()['profile'];s=json.loads((ROOT/'frame/aerodb/sources/schema.json').read_text(encoding='utf-8'));self.assertEqual(schema.errors(p,s),[])

class SpacedDesignators(unittest.TestCase):
    def test_exact_enr_shape_and_common_conversion(self):
        d=data('spaced');before=copy.deepcopy(d);v=read(d,S);self.assertEqual(d,before);self.assertEqual(set(v),{'points','segments','extra','stats'});g,np,ns,info,dates=common.convert(S,d['profile'],sets.Rule(d['profile']),d['texts'],'2030-01-03');self.assertEqual((np,ns),(3,0));self.assertEqual(g['features'][0]['geometry']['coordinates'],[10,45]);self.assertEqual(v['points'][0]['remarks'],RAW.read(d['texts'],d['profile'])['rows'][0]['notes']);self.assertTrue(all('fraRelevance' not in p for p in v['points']))
    def test_no_raw_ledger_keys_escape(self):
        d=data('spaced');self.assertEqual(set(S.identify(d['texts'],d['profile'])),{'part','pages','amendments','latest'});self.assertNotIn('rows',read(d,S));self.assertNotIn('declaredDatum',read(d,S))
    def test_missing_datum_counts_unknown_positions(self):
        d=data('spaced');d['profile']['layout'].pop('coordinateDatum');d['profile']['layout'].pop('datumReference');v=read(d,S);self.assertEqual(v['points'],[]);self.assertEqual(v['stats']['unpositioned'],3)
    def test_printed_datum_works_without_profile_default(self):
        d=data('spaced');d['profile']['layout'].pop('coordinateDatum');d['profile']['layout'].pop('datumReference');d['texts']=[t.replace('DESIGNATOR COORDINATES ATS','DESIGNATOR COORDINATES (WGS84) ATS') for t in d['texts']];self.assertEqual(len(read(d,S)['points']),3)
    def test_ed50_printed_conflict_refuses(self):
        d=data('spaced');d['texts']=[t.replace('DESIGNATOR COORDINATES ATS','DESIGNATOR COORDINATES (ED50) ATS') for t in d['texts']]
        with self.assertRaises(common.Refusal):read(d,S)
    def test_bad_position_is_not_filled_by_profile(self):
        d=data('spaced');d['texts'][0]=d['texts'][0].replace('45 00 00.0 0N','45 60 00.0 0N')
        with self.assertRaises(common.Refusal):read(d,S)
    def test_exact_output_bound(self):
        d=data('spaced');v=read(d,S);n=len(C.dump(v))
        with patch.object(S,'MAX_OUTPUT_CHARS',n):self.assertEqual(read(d,S),v)
        with patch.object(S,'MAX_OUTPUT_CHARS',n-1):
            with self.assertRaises(common.Refusal):read(d,S)

if __name__=='__main__':unittest.main()
