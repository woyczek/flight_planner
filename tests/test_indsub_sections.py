"""Invented subsection IndSub pages: positions, headers and both directions."""
import builtins,copy,hashlib,json,pathlib,sys,unittest
from types import SimpleNamespace
from unittest.mock import patch
ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'tools')]
from aip.package import MemberTexts
from aip.common import Refusal,convert_package
from aip.readers import indsub_package as R
from aip import indsub_sections as S

def tagged(values):
    m=MemberTexts();m.update(values)
    for k,v in m.items():
        one=lambda s:{'sha256':hashlib.sha256(s.encode()).hexdigest(),'bytes':len(s.encode())}
        m.origins[k]=[one(s)for s in v] if isinstance(v,list)else one(v)
    return m

def scene(country='Arcadia',reverse=False):
    cover='<h2>GEN 0.2 RECORD OF AIP AMENDMENTS</h2><table class="GEN_0_2_table"><tr><td>Number</td><td>Publication date</td><td>Effective date</td><td>Inserted by</td></tr><tr><td>AIRAC AMDT 01/32</td><td>01 JAN 2032</td><td>22 JAN 2032</td><td>Fixture</td></tr></table>'
    point=lambda ident,lat:'<tr id="'+ident+'"><td>∆ '+ident+' '+lat+' 0040000E</td>'+('<td></td>'*7)+'</tr>'
    head='<tr>'+''.join('<td rowspan="2">'+x+'</td>'for x in ('Significant point','VOR / DME','Track MAG Rev Track MAG Length (NM)','Vertical limits'))+'<td colspan="2">Direction of cruising levels</td>'+''.join('<td rowspan="2">'+x+'</td>'for x in ('Navigation accuracy','Remarks'))+'</tr><tr><td>MNM FL ODD</td><td>MNM FL EVEN</td></tr>'
    vals=['','','- 180° 1.0'if reverse else '000° - 1.0','FL660 FL195 [C]','210 ↓','200 ↑','RNAV 5','Invented reservation']
    leg='<tr id="XONE_1">'+''.join('<td>'+s+'</td>'for s in vals)+'</tr>'
    route='<h2>ENR 3.2 AREA NAVIGATION ROUTES</h2><table class="ENR_3_2_1_table ENR_3_2_1_Z901_IndSubTable">'+head+'<tr><td>Z901 (RNAV 5)</td></tr>'+point('XONE','420000N')+leg+point('XTWO','420100N')+'</table>'
    m=tagged(dict(cover=cover,gen='<h2>GEN 0.1</h2><p>AIP '+country+', Fixture AIS</p>',datum='<h2>GEN 2.1</h2><p>Datum: WGS84</p>',context='<h2>ENR 3.2 AREA NAVIGATION ROUTES</h2><p>An invented airspace condition requires review.</p>',points='<h2>ENR 4.4 FIXES</h2>',routes=[route]))
    p=dict(id='fixture',country=country,publisher='Fixture AIS',contents=['points','airways'],layout={'routeLayout':'subsection-inline','coverStyle':'amendment-register','parts':['3.2'],'bounds':[40,50,0,10]},members={k:k for k in m})
    return m,p

def changed(m,old,new):
    d=dict(m);d['routes']=[s.replace(old,new)for s in m['routes']];return tagged(d)

class Subsection(unittest.TestCase):
    def test_positions_own_nm_bounds_and_published_permissions(self):
        m,p=scene();r=R.read(m,p);self.assertEqual(len(r['segments']),1);s=r['segments'][0]
        self.assertEqual((s['a']['id'],s['b']['id'],s['lower'],s['upper']),('XONE','XTWO',19500,66000))
        self.assertEqual(s['dir'],'FB');self.assertEqual(s['directionFloors'],{'F':21000,'B':20000});self.assertEqual(s['levelDirections'],{'F':['odd'],'B':['even']})
        self.assertEqual(s['htmlSource']['sha256'],m.origins['routes'][0]['sha256'])
    def test_reverse_track_alone_is_not_reverse_traffic_permission(self):
        m,p=scene(reverse=True);s=R.read(m,p)['segments'][0];self.assertEqual(s['magTracks'],[180]);self.assertEqual(s['dir'],'FB')
        s=R.read(changed(m,'210 ↓','210 ↑'),p)['segments'][0];self.assertNotIn('dir',s);self.assertIn('direction',s['incomplete'])
    def test_both_traffic_orientations_without_heading_inference(self):
        m,p=scene()
        for a,b,want in [('210 ↓','','F'),('','200 ↑','B'),('210 ↑','','B'),('','200 ↓','F')]:
            s=R.read(changed(changed(m,'210 ↓',a),'200 ↑',b),p)['segments'][0]
            self.assertEqual(s['dir'],want)
    def test_missing_unit_wrong_column_or_minimum_header_is_not_a_leg(self):
        m,p=scene()
        for old,new in [('Length (NM)','Length'),('Length (NM)','Length (KM)'),('MNM FL EVEN','Maximum FL EVEN')]:
            r=R.read(changed(m,old,new),p);self.assertFalse(r['segments']);self.assertGreater(r['stats']['missing_headers'],0)
    def test_corrupt_position_distance_or_blank_tracks_never_bridge(self):
        m,p=scene()
        for old,new in [('420100N','990100N'),('1.0</td>','50.0</td>'),('000° - 1.0','- - 1.0'),('XTWO 420100N','XTWO unread')]:
            r=R.read(changed(m,old,new),p);self.assertFalse(r['segments']);self.assertGreater(r['stats']['unread'],0)
    def test_unknown_direction_keeps_source_fact_unknown(self):
        m,p=scene();s=R.read(changed(m,'210 ↓','MAYBE'),p)['segments'][0];self.assertNotIn('dir',s);self.assertIn('direction',s['incomplete'])
    def test_quoted_beacon_identifier_not_country_name(self):
        self.assertEqual(S.inline_point("∆ Invented Beacon DVOR/DME 'XYZ' 420000N 0040000E",[40,50,0,10])['id'],'XYZ')
        self.assertIsNone(S.inline_point("∆ Invented Beacon 'XYZ' 420000N 0040000E",[40,50,0,10]))
    def test_register_dates_are_source_read_not_url_or_clock(self):
        m,p=scene();self.assertEqual(R.identify(m,p)['latest'],{'date':'2032-01-22','amdt':'1/2032'})
        for a,b in [('22 JAN 2032','99 JAN 2032'),('01/32','01/31'),('Effective date','Publication date')]:
            q=dict(m);q['cover']=m['cover'].replace(a,b)
            with self.assertRaises(Refusal):R.identify(tagged(q),p)
    def test_bad_owner_datum_and_foreign_route_section_refuse(self):
        m,p=scene()
        for role,a,b in [('gen','Fixture AIS','Unrelated publisher'),('datum','WGS84','ED50'),('routes','ENR 3.2 AREA','ENR 5.2 AREA')]:
            d=dict(m);d[role]=[s.replace(a,b)for s in d[role]]if isinstance(d[role],list)else d[role].replace(a,b)
            with self.assertRaises(Refusal):R.read(tagged(d),p)
    def test_all_route_roles_and_exact_member_count(self):
        m,p=scene();q=dict(m);q.update({r:[m['routes'][0]]*64 for r in S.ROLES});q=tagged(q)
        self.assertEqual(len(S.members_of(q)),192);q['routes3'].append(m['routes'][0])
        with self.assertRaises(Refusal):S.members_of(q)
    def test_byte_bound_inclusive_and_one_over(self):
        m,p=scene();largest=max(len(s.encode())for v in m.values()for s in (v if isinstance(v,list)else[v]))
        with patch.object(S,'MAX_MEMBER',largest):S.members_of(m)
        with patch.object(S,'MAX_MEMBER',largest-1):
            with self.assertRaises(Refusal):S.members_of(m)
    def test_cell_and_row_bounds_are_inclusive(self):
        m,p=scene();r=R.read(m,p)
        with patch.object(S,'MAX_ROWS',r['stats']['rows']):R.read(m,p)
        with patch.object(S,'MAX_ROWS',r['stats']['rows']-1):
            with self.assertRaises(Refusal):R.read(m,p)
        self.assertEqual(len(R.read(changed(m,'Invented reservation','x'*400),p)['segments']),1)
        with self.assertRaises(Refusal):R.read(changed(m,'Invented reservation','x'*401),p)
    def test_exact_result_bound_and_one_under(self):
        m,p=scene();r=R.read(m,p);n=len(json.dumps(r,ensure_ascii=False,separators=(',',':')))
        with patch.object(S,'MAX_OUTPUT',n):R.read(m,p)
        with patch.object(S,'MAX_OUTPUT',n-1):
            with self.assertRaises(Refusal):R.read(m,p)
    def test_byte_provenance_required_and_html_has_no_pdf_page(self):
        m,p=scene()
        with self.assertRaises(Refusal):R.read(dict(m),p)
        g=convert_package(R,p,SimpleNamespace(name='invented'),m,'2032-01-23')[0]
        self.assertEqual(g['readerStamp']['version'],R.READING)
        for f in g['features']:
            self.assertIn('sha256',f['properties']['htmlSource']);self.assertNotIn('page',f['properties']['htmlSource'])
    def test_second_country_is_only_a_declaration_and_same_input_replays(self):
        for country in ('Arcadia','Borealia'):
            m,p=scene(country);saved=copy.deepcopy(m);a=R.read(m,p)
            with patch.object(builtins,'open',side_effect=AssertionError('no base/old-output IO')):self.assertEqual(R.read(m,p),a)
            self.assertEqual(m,saved);self.assertEqual(len(a['segments']),1)
    def test_actual_eight_megabyte_member_boundary(self):
        m,p=scene();d=dict(m);raw=m['routes'][0];d['routes']=[raw+' '*(S.MAX_MEMBER-len(raw.encode()))]
        self.assertEqual(len(S.members_of(d)),1)
        d['routes'][0]+='x'
        with self.assertRaises(Refusal):S.members_of(d)
    def test_192_distinct_routes_are_read_and_a_duplicate_refuses(self):
        m,p=scene();d=dict(m);all_pages=[m['routes'][0].replace('Z901','Z'+str(901+i))for i in range(192)]
        d.update({role:all_pages[k*64:(k+1)*64]for k,role in enumerate(S.ROLES)})
        self.assertEqual(len(R.read(tagged(d),p)['segments']),192)
        d['routes2'][0]=d['routes'][0]
        with self.assertRaises(Refusal):R.read(tagged(d),p)
    def test_nav_spec_and_accuracy_have_separate_source_ownership(self):
        m,p=scene();q=changed(m,'<td>RNAV 5</td>','<td>+/- 4 NM</td>');s=R.read(q,p)['segments'][0]
        self.assertEqual(s['navSpec'],'RNAV 5');self.assertEqual(s['navigationAccuracy'],'+/- 4 NM')
        self.assertEqual(s['htmlSource']['heading'],'Z901 (RNAV 5)');self.assertIn('availability',s['incomplete'])
    def test_direction_subheaders_own_their_physical_columns(self):
        m,p=scene();q=changed(changed(changed(m,'MNM FL ODD','MNM FL TEMP'),'MNM FL EVEN','MNM FL ODD'),'MNM FL TEMP','MNM FL EVEN')
        s=R.read(q,p)['segments'][0];self.assertEqual(s['levelDirections'],{'F':['even'],'B':['odd']})
    def test_source_context_is_kept_and_oversize_refuses(self):
        m,p=scene();s=R.read(m,p)['segments'][0];self.assertIn('invented airspace condition',s['routeContext']['text']);self.assertEqual(s['routeContext']['sha256'],m.origins['context']['sha256'])
        q=dict(m);q['context']='<h2>ENR 3.2 </h2><p>'+'x'*16001+'</p>'
        with self.assertRaises(Refusal):R.read(tagged(q),p)
    def test_unknown_layout_setting_and_unbounded_owner_refuse(self):
        m,p=scene();p['layout']['ignored']='unsafe'
        with self.assertRaises(Refusal):R.read(m,p)
        m,p=scene();p['country']='x'*81
        with self.assertRaises(Refusal):R.read(m,p)
    def test_second_subsection_reuses_the_same_grammar(self):
        m,p=scene();self.assertEqual(len(R.read(changed(m,'ENR_3_2_1','ENR_3_2_2'),p)['segments']),1)
    def test_converted_json_boundary_is_also_enforced(self):
        m,p=scene();g=convert_package(R,p,SimpleNamespace(name='invented'),m,'2032-01-23')[0]
        n=len(json.dumps(g,ensure_ascii=False,separators=(',',':')))
        with patch.object(S,'MAX_OUTPUT',n):convert_package(R,p,SimpleNamespace(name='invented'),m,'2032-01-23')
        with patch.object(S,'MAX_OUTPUT',n-1):
            with self.assertRaises(Refusal):convert_package(R,p,SimpleNamespace(name='invented'),m,'2032-01-23')
    def test_explicit_foreign_or_unresolved_datum_cannot_hide_behind_gen(self):
        m,p=scene()
        for role in ('points','routes','datum'):
            for note in ('<p>Datum, ED50</p>','<p>Datum:</p><p>ED50</p>','<p>Datum: see GEN 2.1 Pulkovo 1942</p>','<p>Datum=Unknown</p>'):
                q=dict(m);q[role]=[s+note for s in q[role]]if isinstance(q[role],list)else q[role]+note
                with self.assertRaises(Refusal):R.read(tagged(q),p)
    def test_actual_aggregate_byte_boundary_and_one_over(self):
        m,p=scene();d=dict(m);left=S.MAX_TOTAL-sum(len(m[k].encode())for k in ('cover','gen','datum','context','points'));rows=[]
        while left:
            size=min(left,S.MAX_MEMBER);rows.append(' '*size);left-=size
        d['routes']=rows;self.assertEqual(len(S.members_of(d)),len(rows));d['routes'][-1]+='x'
        with self.assertRaises(Refusal):S.members_of(d)
    def test_utf8_bom_is_syntax_not_a_recomputed_document_identity(self):
        m,p=scene();d=tagged({k:['\ufeff'+s for s in v]if isinstance(v,list)else '\ufeff'+v for k,v in m.items()})
        s=R.read(d,p)['segments'][0];self.assertEqual(s['a']['lat'],42.0);self.assertEqual(s['htmlSource']['sha256'],d.origins['routes'][0]['sha256']);self.assertNotEqual(s['htmlSource']['sha256'],m.origins['routes'][0]['sha256'])
    def test_helper_is_in_distributed_zip(self):
        import publish_dist
        self.assertIn('indsub_sections.py',publish_dist.TOOLS_IN['aip'])

if __name__=='__main__':unittest.main()
