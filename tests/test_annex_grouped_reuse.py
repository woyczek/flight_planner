"""Entirely invented scoped Annex pages, geometry and positioned table cells."""
import builtins, copy, io, json, os, pathlib, sys, tempfile, unittest
from html import escape
from unittest.mock import patch
sys.path[:0] = [str(pathlib.Path(__file__).resolve().parents[1]/'tools')]
from aip.readers import annex_package as R
from aip import scoped_annex as S
from aip.common import Refusal


def row(values, kind=None, leg=False):
    return '<tr'+(' class="Table-row-type-'+str(kind)+'"' if kind else '')+'>'+''.join('<td'+(' colspan="2"' if leg and i==0 else '')+'>'+escape(v)+'</td>' for i,v in enumerate(values))+'</tr>'


def document(title,body):
    return '<html><head><meta name="DC.coverage" content="Inland Republic"/><meta name="DC.publisher" content="Inland Office"/><meta name="EM.effectiveDateStart" content="2032-01-22"/></head><body><h2>'+title+'</h2>'+body+'</body></html>'


def source(flow='FB'):
    p={'country':'Inland Republic','publisher':'Inland AIS','layout':{'parts':['3.1','3.3'],'bounds':[30,60,60,95],'headingRow':1,'inline':False,'trueTracks':False,'directionMode':'series-by-direction','directionLabels':['F','B'],'directionColumns':[4,5],'coverStyle':'scoped-short','routeLayout':'grouped-annex','datum':'WGS84','datumRef':'GEN 2.1','datumArea':'Example FIR'}}
    fixes=[('ZALPA','390000N 0800000E'),('ZBRAV','390100N 0800000E'),('ZCHAR','390200N 0800000E')]
    points='<table class="ENR-table">'+''.join(row([a,b,'Z901, Z902']) for a,b in fixes)+'</table>'
    routes=[]
    for conventional in (True,False):
        table='<table class="ENR-table">'
        if not conventional:
            table+=row(['{RNP Type}','Initial Track MAG','Great Circle Dist (NM)','Upper limit Lower limit','FL series','Controlling unit {Airspace class} Remarks'],3)
        table+=row(['Route Remarks: Invented condition before this route.'])+row(['Z902' if conventional else 'Z901 ( RNAV 5)','Route availability: (1) H24'],1)
        for i,(a,b) in enumerate(fixes):
            table+=row(['▲',a,b,'',''],2)
            if i<2:
                values=['','000° 180°','1.0 NM']+(['','FL 400 7 500 ft','8 000 ft','10'] if conventional else ['FL 400 7 500 ft'])+['Odd(1)' if 'F' in flow else '', 'Even(1)' if 'B' in flow else '', 'Invented control']
                table+=row(values,3,True)
        routes.append(document('ENR 3.1' if conventional else 'ENR 3.3',table+'</table>'))
    m={'cover':'<p>Inland Republic Inland AIS Effective date: 22 JAN 2032 AIRAC AIP AMDT 01/32</p>','gen':document('GEN 0.1','<p>Inland AIS</p>'),'datum':document('GEN 2.1','<p>3.1 All published geographical coordinates in the Example FIR indicating latitude and longitude are expressed in terms of the World Geodetic System-1984 (WGS-84) geodetic reference datum.</p>'),'points':document('ENR 4.4',points),'routes':routes}
    return m,p


class GroupedReuse(unittest.TestCase):
    def test_exact_contract_two_layouts_and_both_direction_positions(self):
        for flow in ('F','B','FB'):
            m,p=source(flow);r=R.read(m,p)
            self.assertEqual(set(r),{'points','segments','extra','stats'})
            self.assertEqual((len(r['points']),len(r['segments'])),(3,4))
            self.assertTrue(all(s['dir']==flow and (s['lower'],s['upper'])==(7500,40000) for s in r['segments']))
            self.assertTrue(all(type(v)is int for v in r['stats'].values()))
            self.assertTrue(all(set(p)=={'id','lat','lon','remarks'} for p in r['points']))
            self.assertEqual(R.identify(m,p)['latest'],{'date':'2032-01-22','amdt':'01/2032'})
    def test_candidate_declaration_on_its_own_invented_country_pages(self):
        from aip import schema, sources
        root=pathlib.Path(__file__).resolve().parents[1]
        candidate=json.loads((root/'docs/technique/EAIP_THAILAND_PROFILE_CANDIDATE.json').read_text(encoding='utf-8'))
        errors=schema.errors(candidate,json.loads((root/'frame/aerodb/sources/schema.json').read_text(encoding='utf-8')))
        self.assertEqual(errors,['$.cases: number of items']);self.assertNotIn(candidate['id'],sources.load())
        for flow in ('F','B','FB'):
            m,_=source(flow)
            def replace(s):
                for a,b in [('Inland Republic',candidate['country']),('Inland AIS',candidate['publisher']),('Example FIR',candidate['layout']['datumArea']),('390000N 0800000E','150000N 1010000E'),('390100N 0800000E','150100N 1010000E'),('390200N 0800000E','150200N 1010000E')]:s=s.replace(a,b)
                return s
            m={k:([replace(s) for s in v] if isinstance(v,list) else replace(v)) for k,v in m.items()};r=R.read(m,candidate)
            self.assertEqual(len(r['segments']),4);self.assertEqual({s['dir'] for s in r['segments']},{flow})
            self.assertEqual([(p['lat'],p['lon']) for p in r['points']],[(15.0,101.0),(15.016667,101.0),(15.033333,101.0)])
    def test_route_availability_and_constraints_remain_raw_not_permission(self):
        m,p=source();r=R.read(m,p)
        for s in r['segments']:
            self.assertEqual(s['groupedSource']['routeAvailability'],'Route availability: (1) H24')
            self.assertEqual(s['groupedSource']['tableRemarks'],['Route Remarks: Invented condition before this route.'])
            self.assertIn('availability',s['incomplete']);self.assertIn('other-published-constraints',s['incomplete'])
            self.assertEqual(s['trueTracks'],[]);self.assertEqual(s['groupedSource']['verticalReference'],'unread')
            self.assertNotIn('sha256',s);self.assertNotIn('page',s)
        self.assertIn('Z901, Z902',r['points'][0]['remarks'])
    def test_beacon_spacing_with_own_position(self):
        m,p=source();m['routes']=[t.replace('<td>ZALPA</td>','<td>Invented station ( ZALPA )</td>') for t in m['routes']]
        self.assertEqual(len(R.read(m,p)['segments']),4)
    def test_own_distance_required_no_gap_bridge(self):
        for text in ('19.0 NM','1.0','1.0 KM','unknown'):
            m,p=source();m['routes'][0]=m['routes'][0].replace('1.0 NM',text,1);r=R.read(m,p)
            self.assertEqual(len(r['segments']),3);self.assertGreater(r['stats']['unread'],0)
    def test_damaged_position_or_trailing_prose_is_not_repaired(self):
        for text in ('399900N 0800000E','390100N 0800000E other','390100N 0800000E 390100N 0800000E'):
            m,p=source();m['routes'][0]=m['routes'][0].replace('390100N 0800000E',text);self.assertEqual(len(R.read(m,p)['segments']),2)
    def test_late_header_does_not_change_earlier_bare_route(self):
        m,p=source();old=row(['{RNP Type}','Initial Track MAG','Great Circle Dist (NM)','Upper limit Lower limit','FL series','Controlling unit {Airspace class} Remarks'],3)
        m['routes'][1]=m['routes'][1].replace(old,'').replace('Z901 ( RNAV 5)','Z901').replace('</table>',old+'</table>')
        self.assertEqual(len(R.read(m,p)['segments']),2)
    def test_orphan_and_punctuated_points_are_counted(self):
        m,p=source();original=R.read(m,p);m['routes'][0]=m['routes'][0].replace('<table class="ENR-table">','<table class="ENR-table">'+row(['▲','ZORPH','390300N 0800000E','',''],2))
        r=R.read(m,p);self.assertEqual(len(r['segments']),4);self.assertGreater(r['stats']['unread'],original['stats']['unread'])
        m,p=source();m['points']=m['points'].replace('<td>ZALPA</td>','<td>ZALPA,</td>');r=R.read(m,p);self.assertEqual(len(r['segments']),4);self.assertGreater(r['stats']['unread'],original['stats']['unread'])
        m,p=source();m['points']=m['points'].replace('390000N 0800000E','390000N 0800000E other');self.assertGreater(R.read(m,p)['stats']['unread'],original['stats']['unread'])
    def test_unknown_heading_and_row_break_adjacency(self):
        for extra in (row(['Unknown other route'],1),row(['Unknown route note'])):
            m,p=source();m['routes'][0]=m['routes'][0].replace(row(['▲','ZBRAV','390100N 0800000E','',''],2),extra+row(['▲','ZBRAV','390100N 0800000E','',''],2));r=R.read(m,p)
            self.assertLess(len(r['segments']),4);self.assertGreater(r['stats']['unread'],0)
    def test_unitless_or_bad_band_remains_unknown_and_retained(self):
        for text in ('FL 400 7500','400 7500','FL 400 7 50 ft','FL100 FL200','FL400 5000 FT AGL','FL400 9999999 FT'):
            m,p=source();m['routes']=[s.replace('FL 400 7 500 ft',text) for s in m['routes']];r=R.read(m,p)
            self.assertEqual(len(r['segments']),4)
            self.assertTrue(all(s['lower'] is None and s['upper'] is None and s['groupedSource']['verticalBand']==text for s in r['segments']))
    def test_band_reading_has_no_unit_or_reference_inference(self):
        for text,expected in [('FL460 7 500 FT',(7500,46000)),('18 000 FT 6 000 FT',(6000,18000)),('FL999 SFC',(0,99900)),('FL400 GND',(0,40000))]:
            self.assertEqual(S.band(text),expected)
    def test_source_rows_use_their_own_physical_cells(self):
        for old,new in [('<td>1.0 NM</td>',''),('<td>1.0 NM</td>','<td>1.0 NM</td><td>other</td>'),('colspan="2"','colspan="3"'),('<td>1.0 NM</td>','<td rowspan="2">1.0 NM</td>')]:
            m,p=source();m['routes'][1]=m['routes'][1].replace(old,new,1);self.assertEqual(len(R.read(m,p)['segments']),3)
    def test_closed_physical_declaration(self):
        for key,value in [('directionColumns',[5,4]),('inline',True),('trueTracks',True),('headingRow',4),('directionMode','arrows-by-series')]:
            m,p=source();p['layout'][key]=value
            with self.assertRaises(Refusal):R.read(m,p)
    def test_extra_title_or_point_cells_do_not_shift_the_source(self):
        m,p=source();old=R.read(m,p);m['routes'][0]=m['routes'][0].replace(row(['Z902','Route availability: (1) H24'],1),row(['Z902','Z903','Other title'],1));r=R.read(m,p);self.assertEqual(len(r['segments']),2)
        m,p=source();m['points']=m['points'].replace('<td>Z901, Z902</td>','<td>Z901, Z902</td><td>Other field</td>',1);self.assertGreater(R.read(m,p)['stats']['unread'],old['stats']['unread'])
    def test_header_not_country_selects_this_variant(self):
        m,p=source();m['cover']=m['cover'].replace('Inland Republic','Another Republic');p['country']='Another Republic';m={k:([s.replace('Inland Republic','Another Republic') for s in v] if isinstance(v,list) else v.replace('Inland Republic','Another Republic')) for k,v in m.items()};self.assertEqual(len(R.read(m,p)['segments']),4)
    def test_raw_cell_exact_limit_and_one_more(self):
        for n in (S.MAX_CELL,S.MAX_CELL+1):
            m,p=source();m['routes'][0]=m['routes'][0].replace('Route availability: (1) H24','X'*n)
            if n==S.MAX_CELL:self.assertEqual(len(R.read(m,p)['segments'][0]['groupedSource']['routeAvailability']),n)
            else:
                with self.assertRaises(Refusal):R.read(m,p)
    def test_note_count_exact_limit_and_one_more(self):
        for n in (S.MAX_NOTES,S.MAX_NOTES+1):
            m,p=source();m['routes'][0]=m['routes'][0].replace(row(['Route Remarks: Invented condition before this route.']),row(['Route Remarks: invented.'])*n)
            if n==S.MAX_NOTES:self.assertEqual(len(R.read(m,p)['segments'][0]['groupedSource']['tableRemarks']),n)
            else:
                with self.assertRaises(Refusal):R.read(m,p)
    def test_note_character_limit_and_one_more(self):
        for n in (S.MAX_CONTEXT,S.MAX_CONTEXT+1):
            m,p=source();lengths=[S.MAX_CELL]*3+[n-S.MAX_CELL*3];notes=''.join(row(['Route Remarks: '+'x'*(length-15)]) for length in lengths);m['routes'][0]=m['routes'][0].replace(row(['Route Remarks: Invented condition before this route.']),notes)
            if n==S.MAX_CONTEXT:self.assertEqual(sum(map(len,R.read(m,p)['segments'][0]['groupedSource']['tableRemarks'])),n)
            else:
                with self.assertRaises(Refusal):R.read(m,p)
    def test_output_bound_at_exact_value_and_one_less(self):
        m,p=source();r=R.read(m,p);n=len(json.dumps(r,ensure_ascii=False,allow_nan=False,separators=(',',':')))
        with patch.object(R,'MAX_MIXED_JSON',n):self.assertEqual(R.read(m,p),r)
        with patch.object(R,'MAX_MIXED_JSON',n-1):
            with self.assertRaises(Refusal):R.read(m,p)
    def test_point_and_segment_fact_limits(self):
        m,p=source()
        with patch.object(R.core,'MAX_POINTS',3),patch.object(S,'MAX_SEGMENTS',4):self.assertEqual(len(R.read(m,p)['segments']),4)
        for key,n in [('MAX_POINTS',2),('MAX_SEGMENTS',3)]:
            with patch.object(R.core if key=='MAX_POINTS' else S,key,n):
                with self.assertRaises(Refusal):R.read(m,p)
    def test_no_io_repeated_input_prior_output_and_base(self):
        m,p=source();before=copy.deepcopy((m,p));encoded=lambda:json.dumps(R.read(m,p),sort_keys=True,ensure_ascii=False)
        expected=encoded()
        with tempfile.TemporaryDirectory() as name:
            old=os.getcwd()
            try:
                os.chdir(name)
                for present in (False,True):
                    if present:
                        for n in ('previous.geojson','data/proc/index.json','data/sia/base/points.json'):
                            q=pathlib.Path(n);q.parent.mkdir(parents=True,exist_ok=True);q.write_text('{}')
                    with patch.object(builtins,'open',side_effect=AssertionError('IO')),patch.object(io,'open',side_effect=AssertionError('IO')):self.assertEqual(encoded(),expected)
            finally:os.chdir(old)
        self.assertEqual((m,p),before)


class SourceIdentity(unittest.TestCase):
    def test_edition_country_publisher_sections_and_datum_refusals(self):
        for key,old,new in [('cover','01/32','01/31'),('cover','22 JAN','99 JAN'),('gen','2032-01-22','2032-02-19'),('points','Inland Office','Other Office'),('points','ENR 4.4','ENR 4.1'),('datum','Example FIR','Other FIR'),('datum','WGS-84','ED50')]:
            m,p=source();m[key]=m[key].replace(old,new)
            with self.assertRaises(Refusal):R.identify(m,p)
    def test_missing_and_mixed_route_parts_refuse(self):
        m,p=source();m['routes']=m['routes'][:1]
        with self.assertRaises(Refusal):R.identify(m,p)
        m,p=source();m['routes'][0]=m['routes'][0].replace('ENR 3.1','ENR 3.2')
        with self.assertRaises(Refusal):R.identify(m,p)
    def test_absent_or_weakened_datum_statement_refuses(self):
        for old,new in [('All published','Most published'),('World Geodetic System-1984','Other system'),('All published','In general all published')]:
            m,p=source();m['datum']=m['datum'].replace(old,new)
            with self.assertRaises(Refusal):R.identify(m,p)
    def test_each_member_datum_conflict_refuses(self):
        for role in ('cover','gen','points','datum'):
            m,p=source();m[role]+='<p>Datum: ED50</p>'
            with self.assertRaises(Refusal):R.identify(m,p)
    def test_unknown_named_and_split_datums_are_not_overridden(self):
        for prose in ('Datum: NAD83','Datum, Unknown system','Datum=Other','Datum ED50','Datum</p><p>Unknown'):
            m,p=source();m['points']+='<p>'+prose+'</p>'
            with self.assertRaises(Refusal):R.identify(m,p)
    def test_no_hidden_or_comment_edition_identity(self):
        m,p=source();m['cover']='<!--'+m['cover']+'-->'
        with self.assertRaises(Refusal):R.identify(m,p)
    def test_metadata_must_be_inside_one_real_head(self):
        for old,new in [('<head>',''),('<head>','<head><head>'),('<html>','<html><body>'),('<head>','<!-- <head> -->')]:
            m,p=source();m['gen']=m['gen'].replace(old,new)
            with self.assertRaises(Refusal):R.identify(m,p)
    def test_equal_metadata_repetitions_bounded_and_conflict_refused(self):
        for n in (8,9):
            m,p=source();tag='<meta name="DC.coverage" content="Inland Republic"/>';m['gen']=m['gen'].replace(tag,tag*n)
            if n==8:R.identify(m,p)
            else:
                with self.assertRaises(Refusal):R.identify(m,p)
        m,p=source();m['gen']=m['gen'].replace('</head>','<meta name="DC.coverage" content="Other Republic"/></head>')
        with self.assertRaises(Refusal):R.identify(m,p)
    def test_exact_head_ceiling_and_next_character(self):
        m,p=source();head,tail=m['gen'].split('</head>',1);pad=S.MAX_HEAD-len(head)-len('</head>');m['gen']=head+' '*pad+'</head>'+tail;R.identify(m,p)
        m['gen']=m['gen'].replace('</head>',' </head>')
        with self.assertRaises(Refusal):R.identify(m,p)
    def test_route_member_limit_exact_then_one_more(self):
        m,p=source();a,b=m['routes'];m['routes']=[a]*(S.MAX_MEMBERS-1)+[b];self.assertEqual(R.identify(m,p)['pages'],R.MAX_PAGES)
        m['routes'].append(b)
        with self.assertRaises(Refusal):R.identify(m,p)
    def test_byte_bounds_count_utf8_not_only_characters(self):
        m,p=source();n=max(len(s.encode()) for s in [m[k] for k in ('cover','gen','datum','points')]+m['routes'])
        with patch.object(S,'MAX_MEMBER',n):R.identify(m,p)
        with patch.object(S,'MAX_MEMBER',n-1):
            with self.assertRaises(Refusal):R.identify(m,p)
        n=sum(len(s.encode()) for s in [m[k] for k in ('cover','gen','datum','points')]+m['routes'])
        with patch.object(S,'MAX_TOTAL',n):R.identify(m,p)
        with patch.object(S,'MAX_TOTAL',n-1):
            with self.assertRaises(Refusal):R.identify(m,p)


if __name__=='__main__':unittest.main()
