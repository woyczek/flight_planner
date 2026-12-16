"""Invented compatible Annex tables: existing users and a new metadata/vertical form."""
import builtins,copy,io,json,os,pathlib,sys,tempfile,unittest
from unittest.mock import patch
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'tools'))
from aip.readers import annex_package as R
from aip.common import Refusal

def row(values,kind):return '<tr class="Table-row-type-'+str(kind)+'">'+''.join('<td>'+v+'</td>' for v in values)+'</tr>'

def source(mode='new',flow='FB'):
    country,publisher,lat,lon=('Armenia','ARMATS',40,45) if mode=='new' else ('Estonia','EANS',59,23) if mode=='ee' else ('Latvia','LGS',57,24)
    part='3.2' if mode=='lv' else '3.3';heading=4 if mode=='lv' else 1
    p={'country':country,'publisher':publisher,'layout':{'parts':[part],'bounds':[lat-1,lat+1,lon-1,lon+1],'headingRow':heading,'inline':mode=='lv','trueTracks':mode=='ee','directionMode':'arrows-by-series' if mode=='lv' else 'series-by-direction','directionLabels':['odd','even'] if mode=='lv' else ['F','B'],'directionColumns':[4,5]}}
    m={'cover':'<p>'+country+' '+publisher+' Effective date: 22 JAN 2032'+(' AIP AMDT 09/2032' if mode!='new' else '')+'</p>','gen':'<p>'+publisher+'</p>','points':'<h2>ENR 4.4</h2><table class="ENR-table">','routes':[]}
    coords=[f'{lat:02d}{i:02d}00N {lon:03d}0000E' for i in range(3)];ids=['ZALFA','ZBRAV','ZCHAR']
    m['points']+=''.join(row([name,coord,'Z901','FRA (I)'],3) for name,coord in zip(ids,coords))+'</table>'
    route='<h2>ENR '+part+'</h2><table class="ENR-table">'+row(['Z901 (RNAV 5)',''],heading)
    for i,(ident,coord) in enumerate(zip(ids,coords)):
        route+=row(['▲',ident+' '+coord] if mode=='lv' else ['▲',ident,coord],2)
        if i<2:
            a='↓' if mode=='lv' else 'Odd(1)' if 'F' in flow else ''
            b='↑' if mode=='lv' else 'Even(1)' if 'B' in flow else ''
            band='FL300 / FL100 MNM FLIGHT ALT 7000FT AMSL' if mode=='new' else 'FL300 FL100'
            route+=row(['','000° / 180°','1.0 NM',band,a,b,'Invented control condition'],3)
    m['routes']=[route+'</table>']
    if mode=='new':
        m['gen']='<meta name="EM.effectiveDateStart" content="2032-01-22"/><meta name="EM.number" content="09"/><meta name="EM.year" content="2032"/><meta name="EM.authorityCountry" content="ZZ"/>'+m['gen']
        m['datum']='<html><head><meta name="EM.effectiveDateStart" content="2031-01-01"/><meta name="EM.authorityCountry" content="ZZ"/></head><body><h2>GEN 2.1</h2><p>Datum: WGS84</p></body></html>'
        p['layout'].update(coverStyle='gen-amendment',bandSeparator='slash',datum='WGS84',datumRef='GEN 2.1')
    return m,p

class AnnexVariants(unittest.TestCase):
    def test_existing_estonian_shape_keeps_true_tracks_and_contract(self):
        m,p=source('ee');r=R.read(m,p)
        self.assertEqual(set(r),{'points','segments','extra','stats'})
        self.assertEqual((len(r['points']),len(r['segments'])),(3,2))
        self.assertEqual([s['trueTracks'] for s in r['segments']],[[0,180]]*2)
        self.assertEqual(r['extra'],R.EXTRA);self.assertEqual(r['stats']['unread'],0)
        self.assertTrue(all('verticalNotes' not in s for s in r['segments']))
    def test_existing_latvian_inline_shape_and_arrow_columns(self):
        m,p=source('lv');r=R.read(m,p)
        self.assertEqual((len(r['points']),len(r['segments'])),(3,2))
        self.assertTrue(all(s['dir']=='FB' for s in r['segments']));self.assertTrue(all('track' in s['incomplete'] for s in r['segments']))
    def test_new_vertical_bands_notes_and_directions_in_both_senses(self):
        for flow in ('F','B','FB'):
            m,p=source(flow=flow);r=R.read(m,p)
            self.assertEqual([(s['lower'],s['upper'],s['dir']) for s in r['segments']],[(10000,30000,flow)]*2)
            self.assertTrue(all(s['verticalNotes']=='MNM FLIGHT ALT 7000FT AMSL' and 'vertical-notes' in s['incomplete'] for s in r['segments']))
    def test_slash_band_cannot_accept_a_prefix_of_an_unknown_level(self):
        for bad in ('FL1000', 'SFCX', 'GND2', '7000FTX'):
            m,p=source();m['routes'][0]=m['routes'][0].replace('FL100 MNM FLIGHT ALT 7000FT AMSL',bad)
            result=R.read(m,p)
            self.assertTrue(all(s['lower'] is None and s['upper'] is None and 'vertical-limits' in s['incomplete'] for s in result['segments']))

    def test_metadata_amendment_needs_no_cover_amendment_or_clock(self):
        m,p=source();self.assertEqual(R.identify(m,p),{'latest':{'date':'2032-01-22','amdt':'09/2032'},'pages':2})
    def test_visible_amendment_must_match_metadata_if_present(self):
        m,p=source();m['cover']+='<p>AIP AMDT 09/32</p>';R.identify(m,p)
        m['cover']+='<p>AIP AMDT 10/32</p>'
        with self.assertRaises(Refusal):R.identify(m,p)
    def test_missing_duplicate_untyped_or_conflicting_metadata_refuses(self):
        m,p=source()
        for before,after in [('EM.number','OTHER'),('content="09"','content="FOO"'),('content="2032"','content="2031"'),('2032-01-22','2032-13-45')]:
            q=copy.deepcopy(m);q['gen']=q['gen'].replace(before,after)
            with self.assertRaises(Refusal):R.identify(q,p)
        m['gen']+='<meta name="EM.number" content="09"/>'
        with self.assertRaises(Refusal):R.identify(m,p)
    def test_amendment_number_exact_bounds_and_just_beyond(self):
        for value in ('1','999'):
            m,p=source();m['gen']=m['gen'].replace('content="09"','content="'+value+'"');self.assertEqual(R.identify(m,p)['latest']['amdt'],value+'/2032')
        for value in ('0','1000','-1'):
            m,p=source();m['gen']=m['gen'].replace('content="09"','content="'+value+'"')
            with self.assertRaises(Refusal):R.identify(m,p)
    def test_wrong_owner_section_unknown_cover_and_separator_refuse(self):
        for key,value in [('coverStyle','guess'),('bandSeparator','comma')]:
            m,p=source();p['layout'][key]=value
            with self.assertRaises(Refusal):R.read(m,p)
        m,p=source();m['cover']=m['cover'].replace('Armenia','Other State')
        with self.assertRaises(Refusal):R.identify(m,p)
        m,p=source();m['routes'][0]=m['routes'][0].replace('ENR 3.3','ENR 3.2')
        with self.assertRaises(Refusal):R.identify(m,p)
    def test_new_grammar_cannot_skip_original_datum(self):
        m,p=source();del m['datum']
        with self.assertRaises(Refusal):R.read(m,p)
        m,p=source();m['datum']=m['datum'].replace('WGS84','ED50')
        with self.assertRaises(Refusal):R.read(m,p)
    def test_datum_code_is_not_repaired_by_dash_typography(self):
        m,p=source();m['datum']=m['datum'].replace('WGS84','WGS—84')
        with self.assertRaises(Refusal):R.read(m,p)
    def test_unknown_band_preserved_without_inventing_limits(self):
        m,p=source();m['routes'][0]=m['routes'][0].replace('FL300 / FL100','unknown')
        r=R.read(m,p);self.assertTrue(all(s['lower'] is None and s['upper'] is None and s['verticalNotes'].startswith('unknown') for s in r['segments']))
    def test_bad_distance_or_coordinate_is_counted_without_bridge(self):
        for before,after in [('1.0 NM','100.0 NM'),('400100N','406100N')]:
            m,p=source();m['routes'][0]=m['routes'][0].replace(before,after,1)
            r=R.read(m,p);self.assertGreater(r['stats']['unread'],0);self.assertLess(len(r['segments']),2)
    def test_exact_64_pages_and_one_more(self):
        m,p=source();m['routes']*=64;self.assertEqual(len(R.read(m,p)['segments']),128)
        m['routes'].append(m['routes'][0])
        with self.assertRaises(Refusal):R.read(m,p)
    def test_existing_modes_hold_the_same_page_bound(self):
        for mode in ('ee','lv'):
            m,p=source(mode);m['routes']*=R.MAX_PAGES
            self.assertEqual(len(R.read(m,p)['segments']),2*R.MAX_PAGES)
            m['routes'].append(m['routes'][0])
            with self.assertRaises(Refusal):R.read(m,p)
    def test_native_member_character_bound_and_one_more(self):
        m,p=source('ee');m['routes'][0]+=' '*(R.MAX_MEMBER_CHARS-len(m['routes'][0]))
        self.assertEqual(len(R.read(m,p)['segments']),2)
        m['routes'][0]+=' '
        with self.assertRaises(Refusal):R.read(m,p)

    def test_exact_gen_byte_bound_and_one_more(self):
        m,p=source();m['gen']+=' '*(2000000-len(m['gen']));R.identify(m,p)
        m['gen']+=' '
        with self.assertRaises(Refusal):R.identify(m,p)
    def test_replay_and_disk_independence_for_every_variant(self):
        for mode in ('ee','lv','new'):
            m,p=source(mode);saved=copy.deepcopy((m,p));expected=json.dumps(R.read(m,p),sort_keys=True)
            with tempfile.TemporaryDirectory() as d:
                before=os.getcwd()
                try:
                    os.chdir(d)
                    for n in ('previous.geojson','data/sia/base/points.json','data/proc/index.json'):
                        f=pathlib.Path(n);f.parent.mkdir(parents=True,exist_ok=True);f.write_text('{"invented":true}')
                    with patch.object(builtins,'open',side_effect=AssertionError('reader IO')),patch.object(io,'open',side_effect=AssertionError('reader IO')):
                        self.assertEqual(json.dumps(R.read(m,p),sort_keys=True),expected);self.assertEqual(json.dumps(R.read(m,p),sort_keys=True),expected)
                finally:os.chdir(before)
            self.assertEqual((m,p),saved)

if __name__=='__main__':unittest.main()
