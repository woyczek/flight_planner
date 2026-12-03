"""Invented ENR HTML tables only: the existing Z999 fixture is fictional."""
import sys
import re
import unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
import airnav_eaip as A
import aip_html_series as R
FIX=ROOT/'frame/aerodb/test/fixtures/airnav'

def page():return (FIX/'EI-ENR-3.3-Z999.html').read_text(encoding='utf-8')
def series(text,forward='Odd',backward=''):
    return text.replace('<span>Odd<acronym',f'<span>{forward}<acronym').replace('</span></td><td>\u00a0</td><td align="center">',f'</span></td><td>{backward}</td><td align="center">')

class CruisingSeries(unittest.TestCase):
    def test_published_order_not_course(self):
        s=A.parse_enr33(page())[0]
        self.assertEqual((s['a']['id'],s['b']['id'],s['dir'],s['levelDirections']),('TSD','TSTAC','F',{'F':['odd']}))
        self.assertEqual((s['trk'],s['lower'],s['upper'],s['nm']),(18,7500,24500,33.0))
        s=A.parse_enr33(page().replace('>018<','>270<'))[0]
        self.assertEqual((s['dir'],s['levelDirections']),('F',{'F':['odd']}))
    def test_header_arrows_own_the_columns(self):
        p=page().replace('<th>↓</th><th>↑</th>','<th>↑</th><th>↓</th>')
        s=A.parse_enr33(p)[0];self.assertEqual((s['dir'],s['levelDirections']),('B',{'B':['odd']}))
    def test_both_directions_and_even_forward(self):
        s=A.parse_enr33(series(page(),'Even','Odd'))[0]
        self.assertEqual((s['dir'],s['levelDirections']),('FB',{'F':['even'],'B':['odd']}))
    def test_blank_cells_never_inherit_from_another_table(self):
        first=page();second=series(first,'','').replace('id="Z999"','id="Y999"')
        a,b=A.parse_enr33(first+second)
        self.assertEqual(a['dir'],'F');self.assertNotIn('dir',b);self.assertIn('directionUnread',b)
    def test_unknown_text_refuses_even_a_known_other_column(self):
        s=A.parse_enr33(series(page(),'Odd by clearance','Even'))[0]
        self.assertNotIn('dir',s);self.assertIn('directionUnread',s)
    def test_missing_header_is_not_replaced_by_track_arrows(self):
        s=A.parse_enr33(page().replace('Direction of cruising levels','Other data'))[0]
        self.assertNotIn('dir',s);self.assertIn('directionUnread',s)
    def test_direction_alone_creates_no_phantom_leg(self):
        p=page();start=p.index('<tr id="ENR322023113010184209350156"');end=p.index('</tr><tr id="ENR322023113010184301580169"',start)
        # The nested track/level tables are removed with the complete outer row.
        self.assertEqual(A.parse_enr33(p[:start]+p[end+5:]),[])
    def test_hidden_and_duplicate_rows_are_not_permission(self):
        p=page().replace('class="Table-row-type-3 "','class="Table-row-type-3 deleted"')
        self.assertNotIn('dir',A.parse_enr33(p)[0])
        p=page();tag='<tr id="ENR322023113010184209350156" class="Table-row-type-3 ">'
        self.assertIn(tag,p);p=p.replace(tag,tag+'</tr>'+tag,1)
        self.assertNotIn('dir',A.parse_enr33(p)[0])
    def test_unsupported_span_is_explicit(self):
        p=page().replace('<td><span>Odd','<td rowspan="2"><span>Odd')
        self.assertNotIn('dir',A.parse_enr33(p)[0])
    def test_geojson_preserves_direction_and_audits_unknown(self):
        p44=(FIX/'EI-ENR-4.4-extract.html').read_text(encoding='utf-8')
        for p,complete in [(page(),True),(series(page(),'',''),False)]:
            g,np,ns=A.convert(p44,p,'2026-10-29')
            prop=next(f['properties'] for f in g['features'] if f['properties']['sog']=='airway')
            self.assertTrue(prop['directionRequired']);self.assertEqual(g['directionAudit']['complete'],complete)
            if complete:self.assertEqual((prop['dir'],prop['levelDirections']),('F',{'F':['odd']}))
            else:self.assertNotIn('dir',prop)
    def test_saturated_cell_is_never_cut_into_permission(self):
        p=page().replace('<span>Odd<acronym','<span>Odd'+('<span> </span>'*2005)+'unsupported<acronym')
        self.assertNotIn('dir',A.parse_enr33(p)[0])
    def test_visible_source_endpoints_must_match_the_constructed_edge(self):
        p=page();a=p.index('<tr id="ENR322023113010184208890153"');b=p.index('<tr id="ENR322023113010184209350156"',a)
        hidden=p[a:b].replace('Table-row-type-2 ','Table-row-type-2 deleted').replace('(TSD)','(HID)').replace('512345.6N','513000N')
        s=A.parse_enr33(p[:b]+hidden+p[b:])[0]
        self.assertEqual(s['a']['id'],'HID');self.assertNotIn('dir',s)
        self.assertEqual(s['directionUnread'],['unmatched-direction-endpoints'])
    def test_multiple_distinct_physical_rows_are_not_flattened_into_permission(self):
        p=page();a=p.index('<tr id="ENR322023113010184209350156"');b=p.index('<tr id="ENR322023113010184301580169"',a)
        second=p[a:b].replace('184209350156','184209350999')
        s=A.parse_enr33(p[:b]+second+p[b:])[0]
        self.assertNotIn('dir',s)

    def test_bounds(self):
        p=page().replace('class="Table-row-type-3 "','title="'+'x'*5000+'" class="Table-row-type-3 "')
        self.assertNotIn('dir',A.parse_enr33(p)[0])
        for p in (None,' '*8_000_001):
            with self.assertRaises(ValueError):R.read(p,A.point_id)


class PointLabels(unittest.TestCase):
    def test_only_measured_annotations_leave_the_identifier(self):
        for label,pid in [('AXOPA*','AXOPA'),('AXOPB (FIR BDRY)','AXOPB'),
                          ('AXOPC* (FIR BDRY)','AXOPC')]:
            record=A.point_label(label)
            self.assertEqual(record['id'],pid);self.assertEqual(record['remarks'],'ENR 3.3 label: '+label)
        self.assertNotIn('remarks',A.point_label('AXOPA'))
    def test_unknown_notes_are_not_beacon_identifiers(self):
        self.assertEqual(A.point_id('AXOPA (HOLD)'),'AXOPA (HOLD)')
        self.assertEqual(A.point_id('AXOPA**'),'AXOPA**')
        self.assertEqual(A.point_id('AXOPA (CTA BDRY)'),'AXOPA (CTA BDRY)')
        self.assertEqual(A.point_id('UNKNOWN REFERENCE: TEST DVOR/DME (TSD)'),'TSD')
        self.assertEqual(A.point_id('TEST NDB (TS)'),'TS')
    def test_annotation_keeps_the_direction_endpoint_qualification(self):
        s=A.parse_enr33(page().replace('>TSTAC</span>','>TSTAC*</span>'))[0]
        self.assertEqual(s['b']['id'],'TSTAC');self.assertIn('TSTAC*',s['b']['remarks'])
        self.assertEqual((s['dir'],s['levelDirections']),('F',{'F':['odd']}))
    def test_own_source_position_join_preserves_roles_and_deduplicates(self):
        import copy
        s=A.parse_enr33(page().replace('>TSTAC</span>','>TSTAC (FIR BDRY)</span>'))
        points=[dict(id='TSTAC',lat=52.5,lon=-7.0,remarks='FRA (I).')]
        original=copy.deepcopy((points,s));other=copy.deepcopy(s[0]);other['route']='Y998'
        g=A.to_geojson(points,s+[other],'2026-10-29')
        prop=next(f['properties'] for f in g['features'] if f['properties']['sog']=='point')
        self.assertIn('FRA (I).',prop['remarks']);self.assertIn('FIR BDRY',prop['remarks'])
        self.assertEqual(prop['remarks'].count('ENR 3.3 label:'),1)
        self.assertEqual((points,s),original)
    def test_star_has_no_invented_boundary_role(self):
        s=A.parse_enr33(page().replace('>TSTAC</span>','>TSTAC*</span>'))
        points=[dict(id='TSTAC',lat=52.5,lon=-7.0,remarks='FRA (I).')]
        g=A.to_geojson(points,s,'2026-10-29')
        prop=next(f['properties'] for f in g['features'] if f['properties']['sog']=='point')
        self.assertIn('TSTAC*',prop['remarks']);self.assertNotIn('BDRY',prop['remarks'])
    def test_conflicting_positions_are_never_joined_by_name(self):
        s=A.parse_enr33(page().replace('>TSTAC</span>','>TSTAC*</span>'))
        points=[dict(id='TSTAC',lat=52.6,lon=-7.0,remarks='original')]
        with self.assertRaisesRegex(ValueError,'conflicts with ENR 4.4'):
            A.to_geojson(points,s,'2026-10-29')
        self.assertEqual(points[0]['remarks'],'original')
    def test_label_bound(self):
        with self.assertRaises(ValueError):A.point_label('A'*401)


class HighestUsableLevels(unittest.TestCase):
    NOTE='<acronym title="Highest usable level FL240 ">(2) </acronym>'
    def band(self,p):return A.parse_enr33(p)[0]
    def test_inclusive_cap_is_distinct_from_the_published_column(self):
        s=self.band(page());self.assertEqual((s['lower'],s['upper']),(7500,24500))
        self.assertEqual(s['directionBands'],{'F':{'upper':24000,'upperExclusive':False}})
        n=s['directionEvidence']['notes'][0]
        self.assertEqual((n['reference'],n['scope'],n['upperFt']),('2','leg',24000))
    def test_whole_leg_cap_applies_to_both_published_directions(self):
        from route_engine.directions import valid_metadata
        s=self.band(series(page(),'Odd','Even'))
        self.assertEqual(s['directionBands'],{f:{'upper':24000,'upperExclusive':False} for f in ('F','B')})
        self.assertTrue(valid_metadata(s))
    def test_direction_column_and_reversed_header_own_the_scope(self):
        p=series(page(),'Odd','Even').replace(self.NOTE,'')
        p=p.replace('<span>Odd<acronym','<span>Odd'+self.NOTE+'<acronym')
        s=self.band(p);self.assertEqual(set(s['directionBands']),{'F'})
        s=self.band(p.replace('<th>↓</th><th>↑</th>','<th>↑</th><th>↓</th>'))
        self.assertEqual(set(s['directionBands']),{'B'})
    def test_unreferenced_footer_is_never_applied(self):
        s=self.band(page().replace(self.NOTE,''));self.assertNotIn('directionBands',s);self.assertEqual(s['dir'],'F')
    def test_visible_reference_resolves_its_own_footer_without_a_title(self):
        s=self.band(page().replace(self.NOTE,'<acronym>(2)</acronym>'))
        self.assertEqual(s['directionBands']['F']['upper'],24000)
        self.assertEqual(s['directionEvidence']['notes'][0]['source'],'footer')
    def test_inline_note_remains_explicit_without_a_footer(self):
        s=self.band(re.sub(r'<tfoot>.*?</tfoot>','',page(),flags=re.S))
        self.assertEqual(s['directionBands']['F']['upper'],24000)
        self.assertEqual(s['directionEvidence']['notes'][0]['source'],'inline-title')
    def test_conditions_and_disagreeing_definitions_stay_unknown(self):
        for p in (page().replace('Highest usable level FL240','Highest usable level FL240 if cleared'),
                  page().replace('Highest usable level FL240','Maximum usable level FL240'),
                  page().replace('Highest usable level FL240','HighestusablelevelFL240'),
                  page().replace('title="Highest usable level FL240 "','title="Highest usable level FL090"')):
            s=self.band(p);self.assertNotIn('dir',s);self.assertNotIn('directionBands',s)
            self.assertIn('published-level-note',s['directionUnread'][0])
    def test_duplicate_definition_is_ambiguous(self):
        p=page();record=re.search(r'<p[^>]*Route-segment-remark[^>]*>.*?</p>',p)[0]
        s=self.band(p.replace(record,record+record));self.assertNotIn('dir',s)
    def test_unresolved_reference_is_not_a_permission(self):
        p=re.sub(r'<tfoot>.*?</tfoot>','',page(),flags=re.S).replace(self.NOTE,'<acronym>(2)</acronym>')
        self.assertNotIn('dir',self.band(p))
    def test_same_reference_number_does_not_cross_tables(self):
        p=page()+page().replace('Z999','Y998').replace('Highest usable level FL240','Highest usable level FL090')
        a,b=A.parse_enr33(p);self.assertEqual((a['directionBands']['F']['upper'],b['directionBands']['F']['upper']),(24000,9000))
    def test_unknown_column_scope_is_refused(self):
        p=page().replace(self.NOTE,'');upper=re.search(r'<span[^>]*class="Route-segment-upper"[^>]*>[^<]*</span>',p)[0]
        s=self.band(p.replace(upper,upper+self.NOTE));self.assertNotIn('dir',s)
    def test_cap_outside_published_vertical_band_is_refused(self):
        for level in ('050','250'):
            s=self.band(page().replace('Highest usable level FL240','Highest usable level FL'+level))
            self.assertNotIn('dir',s);self.assertEqual(s['directionUnread'],['inconsistent-published-level-note'])
    def test_deleted_note_does_not_restrict_the_visible_leg(self):
        p=page().replace(self.NOTE,self.NOTE.replace('<acronym ','<acronym class="deleted" '))
        self.assertNotIn('directionBands',self.band(p))
    def test_bad_marker_and_oversized_content_are_never_cut_into_limits(self):
        for p in (page().replace(self.NOTE,self.NOTE.replace('(2)','(x)')),
                  page().replace('title="Highest usable level FL240 "','title="Highest usable level FL240 '+'x'*401+'"')):
            self.assertNotIn('dir',self.band(p))
    def test_geojson_keeps_the_cap_and_failed_notes_keep_unknown_audit(self):
        p44=(FIX/'EI-ENR-4.4-extract.html').read_text(encoding='utf-8')
        g,_,_=A.convert(p44,page(),'2026-10-29')
        prop=next(f['properties'] for f in g['features'] if f['properties']['sog']=='airway')
        self.assertEqual(prop['directionBands']['F']['upper'],24000);self.assertTrue(g['directionAudit']['complete'])
        g,_,_=A.convert(p44,page().replace('Highest usable level FL240','Highest usable level FL240 when active'),'2026-10-29')
        self.assertEqual(g['directionAudit']['unknown'],1);self.assertFalse(g['directionAudit']['complete'])


def with_mea(value='9000 FT',paragraph=None):
    note=paragraph if paragraph is not None else '<p>MEA= <span class="Route-segment-MEA">'+value+'</span></p>'
    pattern=r'(<span[^>]*class="Route-segment-lower"[^>]*>[^<]*</span></td></tr></tbody></table></div>)'
    result,n=re.subn(pattern,lambda m:m[1]+note,page())
    assert n==1
    return result


class MinimumEnrouteAltitudes(unittest.TestCase):
    def band(self,p):return A.parse_enr33(p)[0]
    def test_mea_is_not_the_airway_lower_limit(self):
        s=self.band(with_mea('5000 FT'))
        self.assertEqual((s['lower'],s['upper']),(7500,24500))
        self.assertEqual(s['directionFloors'],{'F':5000})
        self.assertEqual(s['directionEvidence']['minima'][0]['type'],'MEA')
        self.assertEqual(s['directionEvidence']['minima'][0]['minimumFt'],5000)
        self.assertNotIn('_verticalBounds',s)
    def test_higher_mea_is_retained_without_overwriting_the_column(self):
        s=self.band(with_mea());self.assertEqual((s['lower'],s['directionFloors']['F']),(7500,9000))
        self.assertEqual(s['directionBands']['F']['upper'],24000)
    def test_mea_applies_only_to_published_directions(self):
        s=self.band(series(with_mea(),'Odd','Even'));self.assertEqual(s['directionFloors'],{'F':9000,'B':9000})
        s=self.band(series(with_mea(),'','Even'));self.assertEqual(s['directionFloors'],{'B':9000})
    def test_unknown_units_conditions_and_numbers_remain_unknown(self):
        for value in ('5000','5000 M','FL050','5000 FT AGL','5000 FT WHEN ACTIVE','-5000 FT','0 FT','100001 FT','5OOO FT'):
            with self.subTest(value=value):
                s=self.band(with_mea(value));self.assertNotIn('dir',s);self.assertNotIn('directionFloors',s)
    def test_native_role_and_printed_label_are_both_required(self):
        for paragraph in ('<p>MEA= <span>9000 FT</span></p>',
                          '<p><span class="Route-segment-MEA">9000 FT</span></p>'):
            self.assertNotIn('dir',self.band(with_mea(paragraph=paragraph)))
    def test_wrong_header_or_column_does_not_supply_a_minimum(self):
        p,n=re.subn(r'Upper and Lower limits\s+MEA','Other data',with_mea());self.assertEqual(n,1)
        self.assertNotIn('dir',self.band(p))
        paragraph='<p>MEA= <span class="Route-segment-MEA">9000 FT</span></p>'
        p=page().replace('<td><p id=','<td>'+paragraph+'<p id=',1)
        self.assertNotIn('dir',self.band(p))
    def test_mea_above_column_or_referenced_cap_is_refused(self):
        for value in ('24200 FT','25000 FT'):
            s=self.band(with_mea(value));self.assertNotIn('dir',s);self.assertIn('published-MEA:',s['directionUnread'][0])
    def test_duplicate_fields_and_extra_text_are_not_flattened(self):
        para='<p>MEA= <span class="Route-segment-MEA">9000 FT</span></p>'
        for p in (with_mea(paragraph=para+para),with_mea(paragraph=para+'temporary condition')):
            self.assertNotIn('dir',self.band(p))
    def test_minimum_does_not_leak_to_another_route(self):
        a,b=A.parse_enr33(with_mea('5000 FT')+page().replace('Z999','Y998'))
        self.assertEqual(a['directionFloors'],{'F':5000});self.assertNotIn('directionFloors',b)
    def test_nested_markup_is_read_until_the_owning_span_closes(self):
        s=self.band(with_mea('<b>9000</b> FT'));self.assertEqual(s['directionFloors'],{'F':9000})
        s=self.band(with_mea('<span>9000</span> FT'));self.assertEqual(s['directionFloors'],{'F':9000})
        s=self.band(with_mea('<span>9000 FT</span> WHEN ACTIVE'));self.assertNotIn('dir',s)
    def test_deleted_data_does_not_create_a_floor(self):
        paragraph='<p class="deleted">MEA= <span class="Route-segment-MEA">9000 FT</span></p>'
        s=self.band(with_mea(paragraph=paragraph));self.assertEqual(s['dir'],'F');self.assertNotIn('directionFloors',s)
        paragraph='<p>MEA= <span class="Route-segment-MEA deleted">9000 FT</span></p>'
        self.assertNotIn('dir',self.band(with_mea(paragraph=paragraph)))
    def test_vertical_bounds_must_match_the_constructed_edge(self):
        p=with_mea().replace('class="Route-segment-upper"',"class='Route-segment-upper'")
        s=self.band(p);self.assertNotIn('dir',s);self.assertEqual(s['directionUnread'],['unmatched-vertical-bounds'])
    def test_serialized_export_preserves_minimum_and_maximum(self):
        import json
        from route_engine.directions import valid_metadata
        p44=(FIX/'EI-ENR-4.4-extract.html').read_text(encoding='utf-8')
        g,_,_=A.convert(p44,with_mea(),'2026-10-29')
        g=json.loads(json.dumps(g,allow_nan=False));prop=next(f['properties'] for f in g['features'] if f['properties']['sog']=='airway')
        self.assertEqual(prop['directionFloors'],{'F':9000});self.assertEqual(prop['directionBands']['F']['upper'],24000)
        self.assertEqual(prop['lower'],7500);self.assertTrue(valid_metadata(prop));self.assertTrue(g['directionAudit']['complete'])
    def test_unread_mea_cannot_keep_a_complete_direction_audit(self):
        p44=(FIX/'EI-ENR-4.4-extract.html').read_text(encoding='utf-8')
        g,_,_=A.convert(p44,with_mea('9000 M'),'2026-10-29')
        self.assertFalse(g['directionAudit']['complete']);self.assertEqual(g['directionAudit']['unknown'],1)

if __name__=='__main__':unittest.main()
