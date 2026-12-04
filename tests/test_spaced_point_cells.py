"""Invented raw point cells: no datum inference, no role from conditional prose."""
import copy,json,sys,time,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'tools'))
from aip import spaced_point_cells as R,common
import eaip_annexe15 as C

def data():return json.loads((ROOT/'tests/fixtures/aip_spaced_point_cells/pages.json').read_text(encoding='utf-8'))
def read(d=None):
    d=data() if d is None else d
    return R.read(d['texts'],d['profile'])
def ident(n):
    letters=[]
    for _ in range(5):letters.append(chr(65+n%26));n//=26
    return ''.join(reversed(letters))
def headers():return ['NAME-CODE','DESIGNATOR COORDINATES ATS ROUTE OR OTHER ROUTE','REMARKS','including supplementary','definition of positions','12 3 4']
def page(n,rows):
    pre=['© Model AIS','LUFTFAHRTHANDBUCH MODELLAND','AIP XLAND']
    if n==1:pre+=['ENR 4.4 NAME-CODE DESIGNATORS FOR','SIGNIFICANT POINTS']
    return '\n'.join(pre+(headers() if n==1 else [])+rows+([] if n==1 else headers())+['ENR 4.4-'+str(n),'12 NOV 2026','AMDT 005'])
def large(count,note=''):
    d=data();d['texts']=[]
    for start in range(0,count,500):d['texts'].append(page(len(d['texts'])+1,[ident(k)+' 45 00 00.00N 010 00 00.00E'+(' '+note if note else '') for k in range(start,min(start+500,count))]))
    return d

class PointCells(unittest.TestCase):
    def test_exact_raw_shape_and_purity(self):
        d=data();before=copy.deepcopy(d);v=read(d);self.assertEqual(d,before);self.assertEqual(set(v),{'rows','declaredDatum','stats'});self.assertEqual(len(v['rows']),3);self.assertEqual(set(v['rows'][0]),{'id','latitudeDms','longitudeDms','notes','page'});self.assertTrue(all(type(x) is int for x in v['stats'].values()))
    def test_spaced_fraction_is_canonicalized_without_changing_digits(self):
        p=read()['rows'][0];self.assertEqual(p['latitudeDms'],'450000.00N');self.assertEqual(p['longitudeDms'],'0100000.00E')
    def test_dms_numeric_values_and_page_provenance(self):
        a,b,c=read()['rows'];self.assertEqual((C.dms(a['latitudeDms']),C.dms(a['longitudeDms'])),(45.0,10.0));self.assertAlmostEqual(C.dms(b['latitudeDms'])-C.dms(a['latitudeDms']),1/60,places=6);self.assertEqual([a['page'],b['page'],c['page']],[1,1,2])
    def test_no_datum_decimal_position_role_or_route_is_invented(self):
        v=read();self.assertNotIn('segments',v)
        for p in v['rows']:
            self.assertFalse(set(p)&{'lat','lon','datum','fraRelevance','routes','altitude'})
    def test_conditional_fra_and_route_references_remain_exact_notes(self):
        p=read()['rows'][0];self.assertEqual(p['notes'],'Z810 FRA(I): FL200 and ABV\nFRA(E): only by invented condition.');self.assertEqual(read()['rows'][2]['notes'],'')
    def test_another_owner_uses_identical_parser(self):
        d=data();d['profile'].update(country='YLAND',publisher='Other AIS');d['texts']=[t.replace('XLAND','YLAND').replace('Model AIS','Other AIS') for t in d['texts']];self.assertEqual(read(d),read())
    def test_orphan_note_and_invalid_point_row_refuse(self):
        for value in ('Unknown note','ABCD 45 00 00.00N 010 00 00.00E','ABCDE invalid'):
            d=data();d['texts'][0]=d['texts'][0].replace('ABCDE 45 00 00.0 0N 010 00 00.00E Z810 FRA(I): FL200 and ABV',value)
            with self.assertRaises(common.Refusal):read(d)
    def test_malformed_fraction_and_coordinate_ranges_refuse(self):
        for old,new in [('00.0 0N','0 0.00N'),('00.0 0N','00.0000N'),('45 00','45 60'),('010 00 00.00E','180 00 00.001E')]:
            d=data();d['texts']=[t.replace(old,new) for t in d['texts']]
            with self.assertRaises(common.Refusal):read(d)
    def test_poles_and_raw_bound_edges_are_not_rounded_into_range(self):
        for coord in ('90 00 00.001N','50 00 00.001N'):
            d=data();d['texts'][0]=d['texts'][0].replace('45 00 00.0 0N',coord)
            with self.assertRaises(common.Refusal):read(d)
    def test_duplicate_identifier_refuses_even_if_coordinates_agree(self):
        d=data();d['texts'][1]=d['texts'][1].replace('KLMNO 45 02','ABCDE 45 00')
        with self.assertRaises(common.Refusal):read(d)
    def test_title_column_units_owner_footer_and_dates_are_checked(self):
        for old,new in [('NAME-CODE DESIGNATORS FOR','OTHER SECTION'),('ATS ROUTE OR OTHER ROUTE','OTHER UNITS'),('AIP XLAND','AIP YLAND'),('ENR 4.4-2','ENR 4.4-3'),('12 NOV 2026','31 NOV 2026'),('AMDT 005','NO AMENDMENT')]:
            d=data();d['texts']=[t.replace(old,new) for t in d['texts']]
            with self.assertRaises(common.Refusal):read(d)
    def test_data_before_first_heading_and_ambiguous_headings_refuse(self):
        d=data();d['texts'][0]=d['texts'][0].replace('NAME-CODE\n','ABCDE 45 00 00.00N 010 00 00.00E\nNAME-CODE\n',1)
        with self.assertRaises(common.Refusal):read(d)
        d=data();d['texts'][0]=d['texts'][0].replace('ENR 4.4-1','\n'.join(headers())+'\nENR 4.4-1')
        with self.assertRaises(common.Refusal):read(d)
    def test_input_types_and_invalid_profiles_only_raise_refusal(self):
        for value in (None,[],[None]):
            with self.assertRaises(common.Refusal):R.read(value,data()['profile'])
        for value in (None,{}, {'country':'XLAND','publisher':'Model AIS','layout':['bad']}):
            with self.assertRaises(common.Refusal):R.read(data()['texts'],value)
    def test_big_numeric_bounds_never_overflow(self):
        for value in (float('nan'),float('inf'),10**400,True):
            d=data();d['profile']['layout']['bounds'][0]=value
            with self.assertRaises(common.Refusal):read(d)
    def test_exact_serialized_output_and_metadata_limits(self):
        d=data();v=read();limit=len(R.dump(v))
        with patch.object(R,'MAX_OUTPUT_CHARS',limit):self.assertEqual(read(),v)
        with patch.object(R,'MAX_OUTPUT_CHARS',limit-1):
            with self.assertRaises(common.Refusal):read()
        v=R.identify(d['texts'],d['profile']);limit=len(R.dump(v))
        with patch.object(R,'MAX_META_CHARS',limit):self.assertEqual(R.identify(d['texts'],d['profile']),v)
        with patch.object(R,'MAX_META_CHARS',limit-1):
            with self.assertRaises(common.Refusal):R.identify(d['texts'],d['profile'])
    def test_actual_note_limit_and_one_over(self):
        d=data();base='ABCDE 45 00 00.00N 010 00 00.00E';n=R.MAX_NOTE_CHARS;parts=[]
        while n:
            take=min(300,n);parts.append('x'*take);n-=take
            if n:n-=1
        self.assertEqual(len('\n'.join(parts)),R.MAX_NOTE_CHARS);d['texts']=[page(1,[base]+parts)];self.assertEqual(len(read(d)['rows'][0]['notes']),R.MAX_NOTE_CHARS);parts[-1]+='x';d['texts']=[page(1,[base]+parts)]
        with self.assertRaises(common.Refusal):read(d)
    def test_actual_page_text_limit_and_one_over(self):
        d=data();t=d['texts'][0];n=200000-len(t);d['texts'][0]=t+' \n'*(n//2)+' '*(n%2);started=time.monotonic();self.assertEqual(len(read(d)['rows']),3);self.assertLess(time.monotonic()-started,5);d['texts'][0]+=' '
        with self.assertRaises(common.Refusal):read(d)
    def test_actual_page_count_limit_and_one_over(self):
        d=data();d['texts']=[page(k+1,[ident(k)+' 45 00 00.00N 010 00 00.00E']) for k in range(R.MAX_PAGES)];self.assertEqual(len(read(d)['rows']),R.MAX_PAGES);d['texts'].append(page(R.MAX_PAGES+1,['ZZZZZ 45 00 00.00N 010 00 00.00E']))
        with self.assertRaises(common.Refusal):read(d)
    def test_actual_row_count_limit_and_one_over(self):
        d=large(R.MAX_ROWS);self.assertEqual(len(read(d)['rows']),R.MAX_ROWS);d['texts'][-1]=d['texts'][-1].replace('NAME-CODE\n',ident(R.MAX_ROWS)+' 45 00 00.00N 010 00 00.00E\nNAME-CODE\n')
        with self.assertRaises(common.Refusal):read(d)

    def test_actual_total_text_bound_and_one_over_only_total(self):
        d=data();d['texts']=[]
        for k,target in enumerate([200000]*39+[199500,500]):
            t=page(k+1,[ident(k)+' 45 00 00.00N 010 00 00.00E']);n=target-len(t);self.assertGreaterEqual(n,0);d['texts'].append(t+' \n'*(n//2)+' '*(n%2))
        self.assertEqual(sum(map(len,d['texts'])),R.MAX_CHARS);started=time.monotonic();self.assertEqual(len(read(d)['rows']),41);self.assertLess(time.monotonic()-started,5);d['texts'][-1]+=' ';self.assertLess(len(d['texts'][-1]),200000)
        with self.assertRaises(common.Refusal):read(d)
    def test_actual_output_char_limit_and_one_over(self):
        base=large(R.MAX_ROWS);v=read(base);budget=R.MAX_OUTPUT_CHARS-len(R.dump(v))-(len(str(R.MAX_ROWS))-1);q,rem=divmod(budget,R.MAX_ROWS);self.assertGreater(q,0);self.assertLess(q+50,400);rows=[]
        for k in range(R.MAX_ROWS):rows.append(ident(k)+' 45 00 00.00N 010 00 00.00E '+'x'*(q+(k<rem)))
        d=data();d['texts']=[page(i//500+1,rows[i:i+500]) for i in range(0,len(rows),500)];self.assertEqual(len(R.dump(read(d))),R.MAX_OUTPUT_CHARS);d['texts'][0]=d['texts'][0].replace(rows[0],rows[0]+'x',1)
        with self.assertRaises(common.Refusal) as c:read(d)
        self.assertEqual(c.exception.reason,'too-many-objects')
    def test_an_empty_table_does_not_invent_a_point(self):
        d=data();d['texts']=[page(1,[])]
        with self.assertRaises(common.Refusal) as c:read(d)
        self.assertEqual(c.exception.reason,'no-points')

    def test_qualified_conversion_has_exact_enr_shape_and_positions(self):
        d=data();cells=read(d);before=copy.deepcopy(cells);v=R.to_reading(cells,d['profile'],datum='WGS84',datum_reference='GEN 2.1 section 3, invented edition');self.assertEqual(cells,before);self.assertEqual(set(v),{'points','segments','extra','stats'});self.assertEqual((v['points'][0]['lat'],v['points'][0]['lon']),(45,10));self.assertEqual(v['segments'],[]);self.assertTrue(all('fraRelevance' not in p for p in v['points']));self.assertEqual(v['points'][0]['remarks'],cells['rows'][0]['notes'])
    def test_common_conversion_preserves_notes_positions_and_no_roles(self):
        from aip import sets
        d=data();p={**d['profile'],'id':'model','zone':'xx','contents':['points'],'file':'model_{amendment}_{deposit}.geojson'};p['layout']={**p['layout'],'parts':['4.4']}
        class Qualified:
            MAX_PAGES=R.MAX_PAGES
            identify=staticmethod(R.identify)
            @staticmethod
            def read(texts,profile):return R.to_reading(R.read(texts,profile),profile,datum='WGS84',datum_reference='GEN 2.1, invented declaration')
        g,np,ns,info,dates=common.convert(Qualified,p,sets.Rule(p),d['texts'],'2030-01-04');self.assertEqual((np,ns),(3,0));self.assertEqual(g['features'][0]['geometry']['coordinates'],[10,45]);self.assertEqual(g['features'][0]['properties']['remarks'],read(d)['rows'][0]['notes']);self.assertTrue(all('fraRelevance' not in f['properties'] for f in g['features']))
    def test_qualified_conversion_never_defaults_missing_or_other_datum(self):
        for datum,ref in [(None,None),('ED50','GEN 2.1'),('WGS84',''),('WGS84','x'*201),('WGS84','GEN\n2.1')]:
            with self.assertRaises(common.Refusal):R.to_reading(read(),data()['profile'],datum=datum,datum_reference=ref)
    def test_printed_table_datum_is_not_overridden_by_gen_context(self):
        d=data();d['texts']=[t.replace('DESIGNATOR COORDINATES ATS','DESIGNATOR COORDINATES (ED50) ATS') for t in d['texts']];cells=read(d);self.assertEqual(cells['declaredDatum'],'ED50')
        with self.assertRaises(common.Refusal):R.to_reading(cells,d['profile'],datum='WGS84',datum_reference='GEN 2.1')
    def test_table_datum_has_priority_and_same_level_conflict_refuses(self):
        d=data();d['texts'][0]=d['texts'][0].replace('Legend for','Datum ED50\nLegend for');d['texts']=[t.replace('DESIGNATOR COORDINATES ATS','DESIGNATOR COORDINATES (WGS84) ATS') for t in d['texts']];self.assertEqual(read(d)['declaredDatum'],'WGS84');d['texts'][1]=d['texts'][1].replace('(WGS84)','(ED50)')
        with self.assertRaises(common.Refusal):read(d)
    def test_notes_do_not_establish_a_document_datum(self):
        d=data();d['texts'][0]=d['texts'][0].replace('FRA(E): only by invented condition.','Datum WGS84');self.assertIsNone(read(d)['declaredDatum'])
    def test_mutated_source_cells_are_revalidated(self):
        for change in [('latitudeDms','456100N'),('longitudeDms','1800000.001E'),('page',True),('notes',None)]:
            cells=read();cells['rows'][0][change[0]]=change[1]
            with self.assertRaises(common.Refusal):R.to_reading(cells,data()['profile'],datum='WGS84',datum_reference='GEN 2.1')
        cells=read();cells['stats']['rows']=99
        with self.assertRaises(common.Refusal):R.to_reading(cells,data()['profile'],datum='WGS84',datum_reference='GEN 2.1')
    def test_qualified_output_exact_size_and_one_less(self):
        d=data();v=R.to_reading(read(d),d['profile'],datum='WGS84',datum_reference='GEN 2.1');limit=len(R.dump(v))
        cells=read(d)
        with patch.object(R,'MAX_OUTPUT_CHARS',limit):self.assertEqual(R.to_reading(cells,d['profile'],datum='WGS84',datum_reference='GEN 2.1'),v)
        with patch.object(R,'MAX_OUTPUT_CHARS',limit-1):
            with self.assertRaises(common.Refusal):R.to_reading(cells,d['profile'],datum='WGS84',datum_reference='GEN 2.1')
        n=len(R.dump(cells))
        with patch.object(R,'MAX_CELL_INPUT_CHARS',n):self.assertEqual(R.to_reading(cells,d['profile'],datum='WGS84',datum_reference='GEN 2.1'),v)
        with patch.object(R,'MAX_CELL_INPUT_CHARS',n-1):
            with self.assertRaises(common.Refusal):R.to_reading(cells,d['profile'],datum='WGS84',datum_reference='GEN 2.1')

if __name__=='__main__':unittest.main()
