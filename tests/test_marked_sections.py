"""Invented mixed ENR bundle: explicit NIL without regressing RNAV/native facts."""
import copy,json,sys,time,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'tools'))
from aip.readers import marked_sections as R,marked_rnav as B
from aip import common,sets

def data():return json.loads((ROOT/'tests/fixtures/aip_marked_sections/bundle.json').read_text(encoding='utf-8'))
def read(d=None):
    d=data() if d is None else d
    return R.read(d['texts'],d['profile'],native=d['native'])

class MarkedSections(unittest.TestCase):
    def test_exact_shape_purity_and_existing_direction_facts(self):
        d=data();before=copy.deepcopy(d);v=read(d);self.assertEqual(d,before);self.assertEqual(set(v),{'points','segments','extra','stats'});s=v['segments'][0];self.assertEqual((s['a']['id'],s['b']['id'],s['nm'],s['lower'],s['upper'],s['dir']),('ABCDE','FGHIJ',1,10000,20000,'FB'));self.assertEqual(s['levelDirections'],{'F':['odd'],'B':['even']});self.assertEqual(v['stats']['nil_sections'],1)
    def test_document_page_provenance_is_global_in_every_direction_cell(self):
        s=read()['segments'][0];self.assertEqual(s['page'],2);self.assertEqual(s['_endPage'],2);self.assertEqual(s['directionEvidence']['page'],2);self.assertTrue(all(c['page']==2 for c in s['directionEvidence']['columns']))
    def test_common_conversion_keeps_nil_metadata_and_awy(self):
        d=data();g,np,ns,info,dates=common.convert(R,d['profile'],sets.Rule(d['profile']),d['texts'],'2026-11-30',native=d['native']);self.assertEqual((np,ns),(2,1));self.assertEqual(g['routeSections'][0]['part'],'3.1');self.assertTrue(g['routeSections'][0]['publishedNil']);self.assertEqual(info['pages'],2)
    def test_nil_page_after_routes_keeps_original_provenance(self):
        d=data();d['texts'].reverse();d['native'][0]['page']=1;s=read(d)['segments'][0];self.assertEqual((s['page'],s['directionEvidence']['page']),(1,1))
    def test_numeric_and_series_facts_equal_inherited_reader(self):
        d=data();native=copy.deepcopy(d['native']);native[0]['page']=1;a=B.read(d['texts'][1:],d['profile'],native=native)['segments'][0];b=read(d)['segments'][0]
        for k in ('route','a','b','lower','upper','nm','trk','magTracks','dir','levelDirections','directionFloors','directionBands'):self.assertEqual(a.get(k),b.get(k))
    def test_no_native_never_grants_both_ways(self):
        d=data();d['native']=None;v=read(d);self.assertIsNone(v['segments'][0]['dir']);self.assertEqual(v['stats']['direction_unknown'],1)
    def test_nil_is_read_not_taken_from_profile(self):
        for value in ('NOT NIL','NIL\nA1 450000N 0100000E','NIL\nFRA operations need equipment'):
            d=data();d['texts'][0]=d['texts'][0].replace('\nNIL\n','\n'+value+'\n')
            with self.assertRaises(common.Refusal) as c:read(d)
            self.assertEqual(c.exception.reason,'not-routes')
    def test_mixed_other_routes_and_fra_prose_is_not_wholly_nil(self):
        d=data();d['profile']['layout']['nilParts'].append('3.3');d['texts'].append(d['texts'][0].replace('3.1','3.3').replace('Konventionelle Navigationsstrecken ENR 3.3 Conventional navigation routes','SONSTIGE STRECKEN ENR 3.3 OTHER ROUTES').replace('\nNIL\n','\nNIL\n2. DESCRIPTION OF FREE ROUTE AIRSPACE (FRA)\nGNSS REQUIRED\n'))
        with self.assertRaises(common.Refusal) as c:read(d)
        self.assertEqual(c.exception.reason,'not-routes')
    def test_missing_nil_or_route_pages_never_claim_complete_bundle(self):
        for index in (0,1):
            d=data();del d['texts'][index]
            with self.assertRaises(common.Refusal):read(d)
    def test_wrong_owner_sequence_date_and_amendment_refuse(self):
        for old,new in [('XLAND','YLAND'),('Model AIS','Other AIS'),('ENR 3.1-1','ENR 3.1-2'),('12 NOV 2026','31 NOV 2026'),('AMDT 005','NO AMENDMENT')]:
            d=data();d['texts'][0]=d['texts'][0].replace(old,new)
            with self.assertRaises(common.Refusal):read(d)
    def test_nil_cannot_bridge_two_route_continuations(self):
        d=data();r=d['texts'][1];first=r[:r.index('# FGHIJ')]+r[r.index('ENR 3.2 -'):];second='AIP XLAND\nMODEL AIS\n# FGHIJ\n45 01 00.00N 010 00 00.00E\nENR 3.2 - Z810 - 2\n12 NOV 2026\nAMDT 005';d['texts']=[first,d['texts'][0],second];d['native']=None
        with self.assertRaises(common.Refusal):read(d)
    def test_duplicate_native_and_foreign_page_binding_refuse(self):
        for mode in ('duplicate','foreign'):
            d=data()
            if mode=='duplicate':d['native']*=2
            else:d['native'][0]['page']=3
            with self.assertRaises(common.Refusal):read(d)
    def test_oversize_native_numbers_refuse_without_overflow(self):
        for value in (float('nan'),float('inf'),10**400):
            d=data();d['native'][0]['width']=value
            with self.assertRaises(common.Refusal):read(d)
    def test_invalid_profiles_only_raise_closed_refusal(self):
        for value in (None,{}, {'layout':{'nilParts':[{}]}}, {'layout':{'nilParts':['3.1','3.1']}}):
            d=data();d['profile']=value
            with self.assertRaises(common.Refusal):read(d)
    def test_exact_output_bound_and_one_less(self):
        v=read();limit=len(R.dump(v))
        with patch.object(R,'MAX_OUTPUT_CHARS',limit):self.assertEqual(read(),v)
        with patch.object(R,'MAX_OUTPUT_CHARS',limit-1):
            with self.assertRaises(common.Refusal):read()
    def test_exact_identification_output_bound_and_one_less(self):
        d=data();v=R.identify(d['texts'],d['profile']);limit=len(R.dump(v))
        with patch.object(R,'MAX_META_CHARS',limit):self.assertEqual(R.identify(d['texts'],d['profile']),v)
        with patch.object(R,'MAX_META_CHARS',limit-1):
            with self.assertRaises(common.Refusal):R.identify(d['texts'],d['profile'])
    def test_exact_native_json_bound_and_one_over(self):
        d=data();d['native'][0]['padding']='';n=len(R.dump(d['native']));d['native'][0]['padding']='x'*(R.MAX_NATIVE_CHARS-n);self.assertEqual(read(d)['segments'][0]['dir'],'FB');d['native'][0]['padding']+='x'
        with self.assertRaises(common.Refusal):read(d)
    def test_actual_page_text_bound_and_one_over(self):
        d=data();t=d['texts'][0];n=200000-len(t);d['texts'][0]=t+' \n'*(n//2)+' '*(n%2);started=time.monotonic();self.assertEqual(read(d)['segments'][0]['dir'],'FB');self.assertLess(time.monotonic()-started,5);d['texts'][0]+=' '
        with self.assertRaises(common.Refusal):read(d)

    def test_publisher_line_cannot_hide_unread_body_text(self):
        d=data();d['texts'][0]=d['texts'][0].replace('© Model AIS','© Model AIS HIDDEN ROUTE')
        with self.assertRaises(common.Refusal):read(d)
    def test_inherited_minimum_origin_is_remapped_once_for_multiple_legs(self):
        d=data();d['profile']['layout'].update(directionMode='minimum-by-direction',directionLabels=['F','B'],minimumInheritance=True)
        d['texts'][1]=d['texts'][1].replace('ENR 3.2 -','(RNAV) 000 / 180\n1.0\nFL200\nFL100\n# KLMNO\n45 02 00.00N 010 00 00.00E\nENR 3.2 -')
        n=d['native'][0]
        def w(t,x,y):return {'text':t,'font':'ModelSymbol','x0':x-5,'x1':x+5,'top':y,'bottom':y+8}
        n['words'] += [w('FL110',310,250),w('FL120',350,250),w('KLMNO',100,400),w('450200N',120,411),w('0100000E',160,411),w('↓',300,350),w('↑',340,350)]
        n['rules'] += [{'x0':270,'x1':370,'top':330},{'x0':270,'x1':370,'top':380}]
        before=copy.deepcopy(d);v=read(d);self.assertEqual(d,before);self.assertEqual(len(v['segments']),2)
        for seg in v['segments']:
            self.assertEqual(seg['directionFloors'],{'F':11000,'B':12000});self.assertTrue(all(o['page']==2 for o in seg['directionEvidence']['minimumOrigins'].values()))
    def test_cross_page_route_continuation_keeps_global_start_and_end_pages(self):
        d=data();r=d['texts'][1];first=r[:r.index('# FGHIJ')]+r[r.index('ENR 3.2 -'):];second='AIP XLAND\nMODEL AIS\n# FGHIJ\n45 01 00.00N 010 00 00.00E\nENR 3.2 - Z810 - 2\n12 NOV 2026\nAMDT 005';d['texts']=[d['texts'][0],first,second];d['native']=None;s=read(d)['segments'][0];self.assertEqual((s['page'],s['_endPage'],s['nm']),(2,3,1))
    def test_actual_collated_page_count_limit_and_one_over(self):
        d=data();nil,route=d['texts'];d['texts']=[nil.replace('ENR 3.1-1','ENR 3.1-'+str(k)) for k in range(1,R.MAX_PAGES)]+[route];d['native']=None;self.assertEqual(R.identify(d['texts'],d['profile'])['pages'],R.MAX_PAGES);d['texts'].insert(-1,nil.replace('ENR 3.1-1','ENR 3.1-'+str(R.MAX_PAGES)))
        with self.assertRaises(common.Refusal):read(d)
    def test_actual_total_text_bound_and_one_over(self):
        d=data();nil,route=d['texts'];remaining=R.MAX_CHARS-len(route);pages=[];k=1
        while remaining:
            text=nil.replace('ENR 3.1-1','ENR 3.1-'+str(k));target=min(200000,remaining);self.assertGreaterEqual(target,len(text));n=target-len(text);pages.append(text+' \n'*(n//2)+' '*(n%2));remaining-=target;k+=1
        d['texts']=pages+[route];d['native']=None;started=time.monotonic();self.assertEqual(sum(map(len,d['texts'])),R.MAX_CHARS);self.assertTrue(read(d)['segments']);self.assertLess(time.monotonic()-started,5);d['texts'][-1]+=' '
        with self.assertRaises(common.Refusal):read(d)
    def test_actual_output_char_limit_and_one_over(self):
        d=data();header=d['native'][0]['words'][0];header['padding']='';n=len(R.dump(read(d)));header['padding']='x'*(R.MAX_OUTPUT_CHARS-n);self.assertLessEqual(len(R.dump(d['native'])),R.MAX_NATIVE_CHARS);self.assertEqual(len(R.dump(read(d))),R.MAX_OUTPUT_CHARS);header['padding']+='x'
        with self.assertRaises(common.Refusal) as c:read(d)
        self.assertEqual(c.exception.reason,'too-many-objects')

    def test_one_part_cannot_be_both_routes_and_published_nil(self):
        d=data();d['profile']['layout']['parts']=['3.1']
        with self.assertRaises(common.Refusal):R.identify(d['texts'],d['profile'])
    def test_printed_route_part_cannot_borrow_nil_section_identity(self):
        d=data();d['texts'][1]=d['texts'][1].replace('ENR 3.2 -','ENR 3.1 -')
        with self.assertRaises(common.Refusal):R.identify(d['texts'],d['profile'])

    def test_equal_day_uses_the_later_printed_amendment_number(self):
        d=data();d['texts'][0]=d['texts'][0].replace('AMDT 005','AMDT 004');v=R.identify(d['texts'],d['profile']);self.assertEqual(v['latest']['amdt'],'005')
    def test_nil_section_latest_also_resolves_equal_day_amendments(self):
        d=data();second=d['texts'][0].replace('ENR 3.1-1','ENR 3.1-2').replace('AMDT 005','AMDT 006');d['texts'].insert(1,second);v=R.identify(d['texts'],d['profile']);self.assertEqual(v['routeSections'][0]['latest']['amdt'],'006')
    def test_one_way_cells_do_not_become_reciprocal_after_remapping(self):
        for flow,absent,series in [('F','↑','odd'),('B','↓','even')]:
            d=data();d['native'][0]['words']=[w for w in d['native'][0]['words'] if w['text']!=absent];s=read(d)['segments'][0];self.assertEqual(s['dir'],flow);self.assertEqual(s['levelDirections'],{flow:[series]})

if __name__=='__main__':unittest.main()
