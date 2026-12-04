"""Invented ordinary/restricted source collation without installation."""
import copy,json,sys,time,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'tools'),str(ROOT/'tests')]
from aip.readers import guarded_rnav_sections as R,restricted_grid as L
from aip.common import Refusal,convert
from aip.sets import Rule
from restricted_grid_fixtures import document

def data(reverse=False):
    a=json.loads((ROOT/'tests/fixtures/aip_table_sections/spaced.json').read_text(encoding='utf-8'));b=document();b['texts']=[s.replace('MODELSTATE','XLAND').replace('MODEL AIS','Model AIS') for s in b['texts']]
    p=copy.deepcopy(a['profile']);p['layout'].update(parts=['3.2','3.3'],coordinateDatum='WGS84',datumReference='GEN 2.1, invented edition 2030-01-01')
    if reverse:
        texts=b['texts']+a['texts'];ordinary=copy.deepcopy(a['native']);ordinary[0]['page']+=len(b['texts']);restricted=copy.deepcopy(b['native'])
    else:
        texts=a['texts']+b['texts'];ordinary=a['native'];restricted=copy.deepcopy(b['native'])
        for page in restricted:page['page']+=len(a['texts'])
    return {'texts':texts,'profile':p,'native':{'ordinary':ordinary,'restricted':restricted}}

def read(d):return R.read(d['texts'],d['profile'],native=d['native'])
def maximum():
    d=data();ordinary=d['texts'][0:2];blank='THIS PAGE INTENTIONALLY LEFT BLANK\nENR 3.1 - 2 AIP XLAND\nModel AIS, CH-0000 INVENTEDREISSUE AMDT 001 2026\n01 JAN 2026'
    normal=[ordinary[0],blank]+[ordinary[1].replace('ENR 3.2 - 1','ENR 3.2 - '+str(i)) for i in range(1,201)]
    special=document(route_pages=198,blank=True);extra=[s.replace('MODELSTATE','XLAND').replace('MODEL AIS','Model AIS') for s in special['texts']];native=copy.deepcopy(special['native'])
    for page in native:page['page']+=len(normal)
    d.update(texts=normal+extra,native={'ordinary':None,'restricted':native});return d

class Collation(unittest.TestCase):
    def test_stored_invented_bundle(self):
        d=json.loads((ROOT/'tests/fixtures/aip_restricted_grid/bundle.json').read_text(encoding='utf-8'));self.assertEqual(len(read(d)['segments']),2)
    def test_exact_pure_result_retains_both_networks(self):
        d=data();before=copy.deepcopy(d);v=read(d);self.assertEqual(d,before);self.assertEqual(set(v),{'points','segments','extra','stats'});self.assertEqual(len(v['segments']),2)
        mixed=[e for e in v['segments'] if e['publishedUsage']];self.assertEqual(len(mixed),1);self.assertTrue(mixed[0]['publishedUsage']['requiresReview']);self.assertIsNone(next(e for e in v['segments'] if e not in mixed)['publishedUsage'])
    def test_ordinary_facts_equal_inherited_reading(self):
        d=data();profile=copy.deepcopy(d['profile']);profile['layout']['parts']=['3.2'];old=R.ordinary.read(d['texts'][:2],profile,native=d['native']['ordinary']);new=read(d)
        inherited=next(e for e in new['segments'] if e['publishedUsage'] is None);self.assertEqual({k:v for k,v in inherited.items() if k not in ('publishedUsage',)}, {**old['segments'][0],**{k:None for k in new['extra'] if k not in old['extra'] and k!='publishedUsage'}})
    def test_source_order_and_global_provenance(self):
        for reverse in (False,True):
            d=data(reverse);v=read(d);e=next(e for e in v['segments'] if e['publishedUsage']);page=2 if reverse else 4;self.assertEqual((e['page'],e['publishedUsage']['endPage']),(page,page));info=R.identify(d['texts'],d['profile']);self.assertEqual([m['page'] for m in info['amendments']],[1,2,3,4]);self.assertEqual(info['routeSections'][0]['pageAmendments'][0]['page'],3 if reverse else 1)
    def test_common_conversion_preserves_conditional_data_and_nil(self):
        d=data();g,np,ns,info,dates=convert(R,d['profile'],Rule(d['profile']),d['texts'],'2030-01-02',native=d['native']);self.assertEqual(ns,2);self.assertEqual(g['routeSections'][0]['state'],'published-NIL');self.assertTrue(any(f['properties'].get('publishedUsage',{}).get('requiresReview') for f in g['features'] if f['properties'].get('publishedUsage')));json.dumps(g,allow_nan=False)
    def test_component_missing_or_interrupted_refuses(self):
        for change in (lambda d:d.update(texts=d['texts'][:2]),lambda d:d.update(texts=[d['texts'][0],d['texts'][2],d['texts'][1],d['texts'][3]])):
            d=data();change(d)
            with self.assertRaises(Refusal):read(d)
    def test_cross_document_conflict_is_never_filled(self):
        d=data();p=d['native']['restricted'][1]['tables'][0]['rows'][5];p[1]='ABCDE';p[2]='45 00 30.0 N 010 00 00.0 E';d['texts'][3]=d['texts'][3].replace('Z00000','ABCDE').replace('45 00 00.0 N','45 00 30.0 N');v=read(d);self.assertEqual(v['stats']['cross_source_conflicts'],1);self.assertNotIn('ABCDE',[p['id'] for p in v['points']]);self.assertTrue(all('ABCDE' not in (e['a']['id'],e['b']['id']) for e in v['segments']))
    def test_missing_datum_native_or_invalid_profile_refuses(self):
        for change in (lambda d:d['profile']['layout'].pop('coordinateDatum'),lambda d:d['native'].pop('restricted'),lambda d:d['native']['restricted'][0].update(page=99),lambda d:d['profile']['layout'].update(parts=None)):
            d=data();change(d)
            with self.assertRaises(Refusal):read(d)
    def test_inherited_rejected_conflict_cannot_be_restored(self):
        d=data();d['texts'][1]=d['texts'][1].replace('FGHIJ','ABCDE');d['native']['restricted'][1]['tables'][0]['rows'][5][1]='ABCDE';d['texts'][3]=d['texts'][3].replace('Z00000','ABCDE')
        with self.assertRaises(Refusal):read(d)
    def test_result_budget_exact_and_one_under(self):
        d=data();v=read(d);n=len(L.dump({**v,'segments':[]}))+sum(L.segment_size(e)+bool(i) for i,e in enumerate(v['segments']))
        with patch.object(R,'MAX_OUTPUT_CHARS',n):self.assertEqual(read(d),v)
        with patch.object(R,'MAX_OUTPUT_CHARS',n-1):
            with self.assertRaises(Refusal):read(d)
    def test_actual_402_pages_then_403_refuses(self):
        d=maximum();self.assertEqual(len(d['texts']),402);started=time.monotonic();self.assertEqual(len(read(d)['segments']),398);self.assertLess(time.monotonic()-started,8)
        d['texts'].append(d['texts'][-1])
        with self.assertRaises(Refusal):read(d)
    def test_actual_16million_text_budget_then_one_more(self):
        d=maximum()
        for start,end,budget in [(0,202,11000000),(202,402,5000000)]:
            left=budget-sum(len(s) for s in d['texts'][start:end])
            for i in range(start,end):
                take=min(left,200000-len(d['texts'][i]));left-=take;chunks=['\n'] if take else []
                if take:take-=1
                while take:
                    n=min(400,take);chunks.append(' '*(n-1)+'\n');take-=n
                d['texts'][i]+=''.join(chunks)
            self.assertEqual(left,0)
        self.assertEqual(sum(map(len,d['texts'])),16000000);started=time.monotonic();self.assertEqual(len(read(d)['segments']),398);self.assertLess(time.monotonic()-started,8)
        d['texts'][-1]+=' '
        with self.assertRaises(Refusal):read(d)
    def test_native_size_exact_and_one_under(self):
        d=data();n=len(L.dump(d['native']))
        with patch.object(R,'MAX_NATIVE_CHARS',n):self.assertEqual(len(read(d)['segments']),2)
        with patch.object(R,'MAX_NATIVE_CHARS',n-1):
            with self.assertRaises(Refusal):read(d)
if __name__=='__main__':unittest.main()
