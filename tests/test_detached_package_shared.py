"""Invented per-country forms for the shared detached ENR package grammar."""
import builtins
import copy
import io
import json
import os
import pathlib
import sys
import tempfile
import unittest
from unittest.mock import patch
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'tools'))
from aip.readers import detached_package as R
from aip.common import Refusal


def row(values, kind, span=False):
    return '<tr class="Table-row-type-'+str(kind)+'">'+''.join('<td'+(' colspan="2"' if span and i==0 else '')+'>'+v+'</td>' for i,v in enumerate(values))+'</tr>'


def source(seven=True, flow='FB', block=True):
    latitude,longitude=('440000N','0220000E') if seven else ('460000N','0140000E')
    pts=[('ZALFA',latitude,longitude),('ZBRAV',latitude[:2]+'0100N',longitude),('ZCHAR',latitude[:2]+'0200N',longitude)]
    points='<h2>ENR 4.4</h2><table class="ENR-table">'+''.join('<tr><td>'+name+'</td><td>'+lat+' '+lon+'</td><td>Z901</td><td>FRA (I)</td></tr>' for name,lat,lon in pts)+'</table>'
    routes=[]
    for index,(part,cols) in enumerate([('3.1',8),('3.2',7)] if seven else [('3.2',8)]):
        page='<h2>ENR '+part+'</h2><table class="ENR-table">'+row(['Z90'+str(index+1),''],1)
        for n,(name,lat,lon) in enumerate(pts):
            position=lat+' '+lon+('<div><p>ZNN (300 FT), 100.0 4.0 NM</p></div>' if seven and block else '')
            page+=row(['▲',name,position],2)
            if n<2:
                band='FL 205 '+('4000' if part=='3.1' else '7000')+' FT ALT' if seven else 'FL 200 3000 ft AMSL'
                fields=['(RNAV 5)','100° 280°','1.0 NM',band]
                if cols==8: fields+=['10 NM']
                fields+=['Odd(1)' if 'F' in flow else '', 'Even(1)' if 'B' in flow else '', '(1) An invented condition.']
                if not seven: fields=['(RNAV 5)','1.0','','FL 200 3000 ft AMSL','','Odd' if 'F' in flow else '', 'Even' if 'B' in flow else '', 'H24']
                page+=row(fields,3,True)
        page+='</table>';routes.append(page)
    if seven:
        cover='<p>Serbia Invented Service Effective Date: 20 FEB 31 AIRAC AIP AMDT 02/31</p>'
        gen='<meta name="EM.effectiveDateStart" content="2031-02-20"/><meta name="EM.authorityCountry" content="ZZ"/><p>Invented Service GEN 0.1</p>'
        profile={'country':'Serbia','publisher':'Invented Service','layout':{'parts':['3.1','3.2'],'bounds':[40,48,16,25],'distanceColumn':2,'bandColumn':3,'directionColumns':[4,5],'directionMode':'series-by-direction','legColumns':7,'blockSeparators':True,'bandReference':'ALT','coverStyle':'paired-short-year','sectionColumns':[8,7],'sectionDirections':[5,6,4,5],'datum':'WGS84','datumRef':'GEN 2.1'}}
    else:
        cover='<p>Slovenia Invented Service Effective date: 20 FEB 2031 AIP AMDT 02/2031</p>'
        gen='<p>Invented Service GEN 0.1</p>'
        profile={'country':'Slovenia','publisher':'Invented Service','layout':{'parts':['3.2'],'bounds':[44,48,12,18],'distanceColumn':1,'bandColumn':3,'directionColumns':[5,6],'directionMode':'series-by-direction'}}
    members={'cover':cover,'gen':gen,'points':points,'routes':routes}
    if seven:
        members['datum']='<html><head><meta name="EM.effectiveDateStart" content="2030-01-01"/><meta name="EM.authorityCountry" content="ZZ"/></head><body><h2>GEN 2.1</h2><table><tr><td>Datum: WGS84</td></tr></table></body></html>'
    return members,profile


class SharedDetached(unittest.TestCase):
    def test_slovenian_default_form_keeps_its_complete_contract(self):
        m,p=source(False);r=R.read(m,p)
        self.assertEqual(set(r),{'points','segments','extra','stats'})
        self.assertEqual((len(r['points']),len(r['segments'])),(3,2))
        self.assertEqual([(s['lower'],s['upper'],s['dir']) for s in r['segments']],[(3000,20000,'FB')]*2)
        self.assertEqual(r['stats'],{'routes':1,'unread':0,'unjoined':0,'conflicting_points':0,'direction_unknown':0,'track_unread':2,'availability_unread':2})
        self.assertEqual(R.identify(m,p)['latest'],{'date':'2031-02-20','amdt':'02/2031'})

    def test_smatsa_layout_two_parts_uses_each_own_columns(self):
        m,p=source();r=R.read(m,p)
        self.assertEqual((len(r['points']),len(r['segments'])),(3,4))
        self.assertEqual([(s['route'],s['lower'],s['upper']) for s in r['segments']],[('Z901',4000,20500)]*2+[('Z902',7000,20500)]*2)
        self.assertEqual(r['stats']['unread'],0)
        self.assertTrue(all('track' in s['incomplete'] and 'trk' not in s for s in r['segments']))
        self.assertTrue(all('invented condition' in s['remarks'] for s in r['segments']))

    def test_smatsa_layout_published_directions_in_both_senses(self):
        for flow in ('F','B','FB'):
            with self.subTest(flow=flow):
                m,p=source(flow=flow);r=R.read(m,p)
                self.assertEqual([s['dir'] for s in r['segments']],[flow]*4)
                self.assertTrue(all(s.get('levelDirections') for s in r['segments']))

    def test_native_block_boundaries_are_not_coordinate_repairs(self):
        m,p=source();r=R.read(m,p);self.assertEqual(len(r['segments']),4)
        p['layout']['blockSeparators']=False;r=R.read(m,p)
        self.assertFalse(r['segments']);self.assertGreater(r['stats']['unread'],0)

    def test_wrong_columns_do_not_shift_neighbor_cells(self):
        m,p=source();p['layout']['sectionColumns']=[7,8]
        r=R.read(m,p);self.assertFalse(r['segments']);self.assertGreater(r['stats']['unread'],0)

    def test_missing_nm_does_not_bridge(self):
        m,p=source();m['routes'][0]=m['routes'][0].replace('1.0 NM','unread',1)
        r=R.read(m,p);self.assertEqual(len(r['segments']),3);self.assertGreater(r['stats']['unread'],0)

    def test_distance_mismatch_is_not_repaired(self):
        m,p=source();m['routes'][0]=m['routes'][0].replace('1.0 NM','40.0 NM',1)
        r=R.read(m,p);self.assertEqual(len(r['segments']),3)

    def test_unknown_altitude_reference_does_not_supply_feet(self):
        m,p=source();m['routes'][0]=m['routes'][0].replace('FT ALT','FT AGL')
        r=R.read(m,p);self.assertTrue(all(s['lower'] is None for s in r['segments'][:2]))
        self.assertTrue(all(s['lower']==7000 for s in r['segments'][2:]))

    def test_alt_branch_does_not_change_default_amsl_grammar(self):
        m,p=source(False);m['routes'][0]=m['routes'][0].replace('ft AMSL','ft ALT')
        self.assertTrue(all(s['lower'] is None for s in R.read(m,p)['segments']))

    def test_invalid_declaration_settings_refuse(self):
        m,p=source()
        for key,value in [('legColumns',True),('legColumns',9),('blockSeparators','yes'),('bandReference','AGL'),('sectionColumns',[8]),('sectionColumns',[8,9]),('sectionDirections',[5,6,4]),('sectionDirections',[5,6,7,5]),('sectionDirections',[5,5,4,5])]:
            with self.subTest(key=key,value=value):
                q=copy.deepcopy(p);q['layout'][key]=value
                with self.assertRaises(Refusal):R.read(m,q)

    def test_unknown_cover_style_refuses(self):
        m,p=source();p['layout']['coverStyle']='guess'
        with self.assertRaises(Refusal):R.identify(m,p)

    def test_short_year_needs_real_matching_full_date_not_the_clock(self):
        m,p=source();self.assertEqual(R.identify(m,p)['latest'],{'date':'2031-02-20','amdt':'02/2031'})
        for before,after in [('2031-02-20','2030-02-20'),('2031-02-20','2031-02-21'),('2031-02-20','2031-13-45')]:
            q=copy.deepcopy(m);q['gen']=q['gen'].replace(before,after)
            with self.assertRaises(Refusal):R.identify(q,p)
        m['gen']='<p>GEN 0.1</p>'
        with self.assertRaises(Refusal):R.identify(m,p)

    def test_duplicate_metadata_amendment_or_cover_date_refuse(self):
        m,p=source()
        for key,suffix in [('gen','<meta name="EM.effectiveDateStart" content="2031-02-20"/>'),('cover','<p>AIP AMDT 03/31</p>'),('cover','<p>Effective Date: 20 FEB 31</p>')]:
            q=copy.deepcopy(m);q[key]+=suffix
            with self.assertRaises(Refusal):R.identify(q,p)

    def test_wrong_publisher_country_and_hidden_only_owner_refuse(self):
        m,p=source()
        for key,value in [('country','Other country'),('publisher','Other service')]:
            q=copy.deepcopy(p);q[key]=value
            with self.assertRaises(Refusal):R.identify(m,q)
        m['cover']=m['cover'].replace('Serbia','<!-- Serbia -->')
        with self.assertRaises(Refusal):R.identify(m,p)

    def test_sections_must_be_present_and_unambiguous(self):
        m,p=source()
        for routes in (m['routes'][:1],[m['routes'][0].replace('ENR 3.1','ENR 3.3'),m['routes'][1]],[m['routes'][0].replace('<h2>ENR 3.1</h2>','<h2>ENR 3.1</h2><h2>ENR 3.2</h2>'),m['routes'][1]]):
            q=copy.deepcopy(m);q['routes']=routes
            with self.assertRaises(Refusal):R.identify(q,p)
        q=copy.deepcopy(m);q['routes'][0]=q['routes'][0].replace('ENR 3.1','ENR 3.3')
        with self.assertRaises(Refusal):R.read(q,p)

    def test_new_country_needs_its_published_gen_datum(self):
        m,p=source();del m['datum']
        with self.assertRaises(Refusal):R.read(m,p)

    def test_contradictory_unknown_future_or_foreign_datum_refuses(self):
        m,p=source()
        for before,after in [('WGS84','ED50'),('WGS84','FOO'),('2030-01-01','2032-01-01'),('content="ZZ"','content="AA"'),('GEN 2.1','GEN 3.1')]:
            q=copy.deepcopy(m);q['datum']=q['datum'].replace(before,after)
            with self.subTest(after=after):
                with self.assertRaises(Refusal):R.read(q,p)

    def test_one_part_form_still_works(self):
        m,p=source();m['routes']=m['routes'][1:];p['layout'].update(parts=['3.2'],sectionColumns=[7],sectionDirections=[4,5])
        self.assertEqual(len(R.read(m,p)['segments']),2)
        self.assertEqual(R.identify(m,p)['pages'],2)

    def test_exact_datum_input_bound_and_one_over(self):
        m,p=source();body=m['datum'];m['datum']=body+' '*(2000000-len(body))
        self.assertEqual(len(R.read(m,p)['segments']),4)
        m['datum']+=' '
        with self.assertRaises(Refusal):R.read(m,p)

    def test_nested_or_nonclosed_section_settings_refuse_as_values(self):
        m,p=source()
        for parts in ([['3.1'],'3.2'],['3.1','3.1'],['3.1','3.4']):
            q=copy.deepcopy(p);q['layout']['parts']=parts
            with self.assertRaises(Refusal):R.read(m,q)

    def test_exact_64_pages_and_one_over(self):
        m,p=source(False);m['routes']*=64
        self.assertEqual(len(R.read(m,p)['segments']),128)
        m['routes'].append(m['routes'][0])
        with self.assertRaises(Refusal):R.read(m,p)

    def test_exact_member_character_bound_and_one_over(self):
        m,p=source(False);base=m['routes'][0];m['routes']=[base+' '*(R.MAX_MEMBER_CHARS-len(base))]
        self.assertEqual(len(R.read(m,p)['segments']),2)
        m['routes'][0]+=' '
        with self.assertRaises(Refusal):R.read(m,p)

    def test_source_rows_conflicts_and_duplicate_leg_cells_stay_counted(self):
        m,p=source();m['points']=m['points'].replace('440000N 0220000E','450000N 0220000E')
        r=R.read(m,p);self.assertEqual(r['stats']['conflicting_points'],1)
        self.assertEqual(len(r['segments']),2)

    def test_replay_and_disk_independence_for_both_countries(self):
        for seven in (False,True):
            m,p=source(seven);before=copy.deepcopy((m,p));expected=json.dumps(R.read(m,p),sort_keys=True)
            with tempfile.TemporaryDirectory() as d:
                old=os.getcwd()
                try:
                    os.chdir(d)
                    for n in ('previous.geojson','data/sia/base/aerodromes.json','data/proc/2031-02-20/ZZZZ.json'):
                        f=pathlib.Path(n);f.parent.mkdir(parents=True,exist_ok=True);f.write_text('{"invented":true}')
                    with patch.object(builtins,'open',side_effect=AssertionError('reader IO')),patch.object(io,'open',side_effect=AssertionError('reader IO')):
                        self.assertEqual(json.dumps(R.read(m,p),sort_keys=True),expected)
                        self.assertEqual(json.dumps(R.read(m,p),sort_keys=True),expected)
                        self.assertEqual(R.identify(m,p)['latest']['date'],'2031-02-20')
                finally:os.chdir(old)
            self.assertEqual((m,p),before)

if __name__=='__main__':unittest.main()
