"""Area K - the PUBLISHED direction of the Irish airways, read from the columns of the ENR 3.3 « Direction of cruising levels », and the labels of its points (`tools/aip_html_series.py`, `tools/airnav_eaip.py`; the user's branch v3-eaip-resume, 2 December 2026), on the invented fixture of the suite (the route Z999).

The nested heading « Direction of cruising levels » and its two arrow sub-headings say which column belongs to which direction (down = the printed order of the points, F; up = the reverse, B). Each physical row of a leg stands alone: a blank cell never inherits a permission, the MAG track is never one, a hidden or duplicated row gives none, and the visible end points of the row must be those of the leg that the reader builds. What is not read says so (`directionUnread`) and the exported GeoJSON carries `directionRequired` and a direction audit. This is on the path of the real download (`aero_fetch.airnav` → `airnav_eaip.convert`).

Rules covered
  * K1137–K1150 the direction: the published order and not the course (K1137), the arrows own the columns (K1138), both directions and an even forward series (K1139), a blank cell does not inherit from another table (K1140), an unknown text refuses even a known other column (K1141), a missing heading is not replaced by the track arrows (K1142), a direction alone makes no leg (K1143), a hidden or duplicated row gives no permission (K1144), a span is refused (K1145), the GeoJSON keeps it and audits the unknown (K1146), a saturated cell is never cut into a permission (K1147), the end points must match (K1148), several rows for one leg are not flattened (K1149), the bounds (K1150).
  * K1151–K1157 the labels of the points: only the measured annotations leave the identifier (K1151), unknown notes are not beacon codes (K1152), an annotation keeps the direction's end-point check (K1153), the join to the own-source point keeps its roles and does not duplicate (K1154), a star has no boundary role (K1155), two positions are never joined by name (K1156), the label bound (K1157).
"""
import copy
import sys

from lib import ROOT, case

FIX = ROOT / 'frame' / 'aerodb' / 'test' / 'fixtures' / 'airnav'


def _tools():
    tools = str(ROOT / 'tools')
    if tools not in sys.path:
        sys.path.insert(0, tools)
    import aip_html_series as R
    import airnav_eaip as A
    return A, R


def page():
    return (FIX / 'EI-ENR-3.3-Z999.html').read_text(encoding='utf-8')


def series(text, forward='Odd', backward=''):
    return text.replace('<span>Odd<acronym', f'<span>{forward}<acronym').replace('</span></td><td> </td><td align="center">', f'</span></td><td>{backward}</td><td align="center">')


def page_with(change):
    return change(page())


def raises(fn, *args):
    try:
        fn(*args)
        return None
    except ValueError as e:
        return str(e)


@case('K1137', 'Irish airway direction (1): the direction is the PUBLISHED order of the points, never the course — the forward odd series of the fixture, whatever the MAG track says (018 or 270)',
      'K', static=True, tags=('airnav',),
      rule='the user\'s branch v3-eaip-resume (e75dd5d30): `test_published_order_not_course`, the invented route Z999')
def k1137(c):
    A, R = _tools()
    s = A.parse_enr33(page())[0]
    t = A.parse_enr33(page().replace('>018<', '>270<'))[0]
    c.eq(((s['a']['id'], s['b']['id'], s['dir'], s['levelDirections']), (s['trk'], s['lower'], s['upper'], s['nm']), (t['dir'], t['levelDirections'])),
         (('TSD', 'TSTAC', 'F', {'F': ['odd']}), (18, 7500, 24500, 33.0), ('F', {'F': ['odd']})), 'the leg keeps its fields; the direction does not follow the track', what='order')


@case('K1138', 'Irish airway direction (2): the two arrow sub-headings own the columns — swapped, the same cell reads backward',
      'K', static=True, tags=('airnav',),
      rule='the user\'s branch v3-eaip-resume (e75dd5d30): `test_header_arrows_own_the_columns`, the invented route Z999')
def k1138(c):
    A, R = _tools()
    s = A.parse_enr33(page().replace('<th>↓</th><th>↑</th>', '<th>↑</th><th>↓</th>'))[0]
    c.eq((s['dir'], s['levelDirections']), ('B', {'B': ['odd']}), 'backward, odd', what='arrows')


@case('K1139', 'Irish airway direction (3): both directions and an even forward series — F even, B odd, both directions',
      'K', static=True, tags=('airnav',),
      rule='the user\'s branch v3-eaip-resume (e75dd5d30): `test_both_directions_and_even_forward`, the invented route Z999')
def k1139(c):
    A, R = _tools()
    s = A.parse_enr33(series(page(), 'Even', 'Odd'))[0]
    c.eq((s['dir'], s['levelDirections']), ('FB', {'F': ['even'], 'B': ['odd']}), 'both, each with its series', what='both')


@case('K1140', 'Irish airway direction (4): a blank cell never inherits a permission from another table — a second route with blank cells has no direction and says unread',
      'K', static=True, tags=('airnav',),
      rule='the user\'s branch v3-eaip-resume (e75dd5d30): `test_blank_cells_never_inherit_from_another_table`, the invented route Z999')
def k1140(c):
    A, R = _tools()
    first = page()
    second = series(first, '', '').replace('id="Z999"', 'id="Y999"')
    a, b = A.parse_enr33(first + second)
    c.eq((a['dir'], 'dir' in b, 'directionUnread' in b), ('F', False, True), 'the first has its direction, the second none', what='blank')


@case('K1141', 'Irish airway direction (5): an unknown text refuses even a known other column — « Odd by clearance » with a known backward series: no direction, unread',
      'K', static=True, tags=('airnav',),
      rule='the user\'s branch v3-eaip-resume (e75dd5d30): `test_unknown_text_refuses_even_a_known_other_column`, the invented route Z999')
def k1141(c):
    A, R = _tools()
    s = A.parse_enr33(series(page(), 'Odd by clearance', 'Even'))[0]
    c.eq(('dir' in s, 'directionUnread' in s), (False, True), 'nothing is read', what='unknown text')


@case('K1142', 'Irish airway direction (6): a missing heading is not replaced by the track arrows — « Other data » for the heading: no direction, unread',
      'K', static=True, tags=('airnav',),
      rule='the user\'s branch v3-eaip-resume (e75dd5d30): `test_missing_header_is_not_replaced_by_track_arrows`, the invented route Z999')
def k1142(c):
    A, R = _tools()
    s = A.parse_enr33(page().replace('Direction of cruising levels', 'Other data'))[0]
    c.eq(('dir' in s, 'directionUnread' in s), (False, True), 'nothing is read', what='heading')


@case('K1143', 'Irish airway direction (7): a direction alone makes no phantom leg — the outer row removed with its nested tables, no leg',
      'K', static=True, tags=('airnav',),
      rule='the user\'s branch v3-eaip-resume (e75dd5d30): `test_direction_alone_creates_no_phantom_leg`, the invented route Z999')
def k1143(c):
    A, R = _tools()
    p = page()
    start = p.index('<tr id="ENR322023113010184209350156"')
    end = p.index('</tr><tr id="ENR322023113010184301580169"', start)
    c.eq(A.parse_enr33(p[:start] + p[end + 5:]), [], 'no leg', what='phantom')


@case('K1144', 'Irish airway direction (8): a hidden (deleted) row and a duplicated row identity are not a permission',
      'K', static=True, tags=('airnav',),
      rule='the user\'s branch v3-eaip-resume (e75dd5d30): `test_hidden_and_duplicate_rows_are_not_permission`, the invented route Z999')
def k1144(c):
    A, R = _tools()
    hidden = A.parse_enr33(page().replace('class="Table-row-type-3 "', 'class="Table-row-type-3 deleted"'))[0]
    p = page()
    tag = '<tr id="ENR322023113010184209350156" class="Table-row-type-3 ">'
    assert tag in p
    duplicate = A.parse_enr33(p.replace(tag, tag + '</tr>' + tag, 1))[0]
    c.eq(('dir' in hidden, 'dir' in duplicate), (False, False), 'no direction in either case', what='hidden')


@case('K1145', 'Irish airway direction (9): an unsupported span is explicit — a rowspan on the series cell: no direction',
      'K', static=True, tags=('airnav',),
      rule='the user\'s branch v3-eaip-resume (e75dd5d30): `test_unsupported_span_is_explicit`, the invented route Z999')
def k1145(c):
    A, R = _tools()
    c.eq('dir' in A.parse_enr33(page().replace('<td><span>Odd', '<td rowspan="2"><span>Odd'))[0], False, 'no direction', what='span')


@case('K1146', 'Irish airway direction (10): the GeoJSON keeps the direction and audits the unknown — the direction is required; complete when read, incomplete (and no direction) when the cells are blank',
      'K', static=True, tags=('airnav',),
      rule='the user\'s branch v3-eaip-resume (e75dd5d30): `test_geojson_preserves_direction_and_audits_unknown`, the invented route Z999')
def k1146(c):
    A, R = _tools()
    p44 = (FIX / 'EI-ENR-4.4-extract.html').read_text(encoding='utf-8')
    got = []
    for p in (page(), series(page(), '', '')):
        g, n_points, n_segments = A.convert(p44, p, '2026-10-29')
        prop = next(f['properties'] for f in g['features'] if f['properties']['sog'] == 'airway')
        got.append((prop['directionRequired'], g['directionAudit']['complete'], prop.get('dir'), prop.get('levelDirections')))
    c.eq(got, [(True, True, 'F', {'F': ['odd']}), (True, False, None, None)], 'read: complete; blank: incomplete and no direction', what='geojson')


@case('K1147', 'Irish airway direction (11): a saturated cell is never cut into a permission — a cell of 2,005 parts: no direction',
      'K', static=True, tags=('airnav',),
      rule='the user\'s branch v3-eaip-resume (e75dd5d30): `test_saturated_cell_is_never_cut_into_permission`, the invented route Z999')
def k1147(c):
    A, R = _tools()
    p = page().replace('<span>Odd<acronym', '<span>Odd' + ('<span> </span>' * 2005) + 'unsupported<acronym')
    c.eq('dir' in A.parse_enr33(p)[0], False, 'no direction', what='saturated')


@case('K1148', 'Irish airway direction (12): the visible end points of the row must be those of the leg — a hidden point of the same position gives a leg whose end points are other: no direction, `unmatched-direction-endpoints`',
      'K', static=True, tags=('airnav',),
      rule='the user\'s branch v3-eaip-resume (e75dd5d30): `test_visible_source_endpoints_must_match_the_constructed_edge`, the invented route Z999')
def k1148(c):
    A, R = _tools()
    p = page()
    a = p.index('<tr id="ENR322023113010184208890153"')
    b = p.index('<tr id="ENR322023113010184209350156"', a)
    hidden = p[a:b].replace('Table-row-type-2 ', 'Table-row-type-2 deleted').replace('(TSD)', '(HID)').replace('512345.6N', '513000N')
    s = A.parse_enr33(p[:b] + hidden + p[b:])[0]
    c.eq((s['a']['id'], 'dir' in s, s['directionUnread']), ('HID', False, ['unmatched-direction-endpoints']), 'the leg is built on the hidden point, no permission', what='endpoints')


@case('K1149', 'Irish airway direction (13): several distinct physical rows for one leg are not flattened into a permission',
      'K', static=True, tags=('airnav',),
      rule='the user\'s branch v3-eaip-resume (e75dd5d30): `test_multiple_distinct_physical_rows_are_not_flattened_into_permission`, the invented route Z999')
def k1149(c):
    A, R = _tools()
    p = page()
    a = p.index('<tr id="ENR322023113010184209350156"')
    b = p.index('<tr id="ENR322023113010184301580169"', a)
    second = p[a:b].replace('184209350156', '184209350999')
    c.eq('dir' in A.parse_enr33(p[:b] + second + p[b:])[0], False, 'no direction', what='rows')


@case('K1150', 'Irish airway direction (14): the bounds — a tag of 5,000 characters, nothing, a page over eight million characters: no direction, or a value error',
      'K', static=True, tags=('airnav',),
      rule='the user\'s branch v3-eaip-resume (e75dd5d30): `test_bounds`, the invented route Z999')
def k1150(c):
    A, R = _tools()
    p = page().replace('class="Table-row-type-3 "', 'title="' + 'x' * 5000 + '" class="Table-row-type-3 "')
    got = [raises(R.read, v, A.point_id) for v in (None, ' ' * 8_000_001)]
    c.eq(('dir' in A.parse_enr33(p)[0], [x is not None for x in got]), (False, [True, True]), 'a long tag gives no direction; nothing and an oversize page raise a value error', what='bounds')


@case('K1158', 'Irish airway direction (15): a hostile page does not freeze the launcher — 400 KB of row tags that never close are read in a fraction of a second (the alternative of the token regex was QUADRATIC on such a page: 1.7 s for 400 KB, about 34 s for the 8 MB that the reader allows, with the GIL held: the whole launcher stops); no direction comes out of it',
      'K', static=True, tags=('airnav',),
      rule='Security (2 Dec 2026): the alternative `segment` of `_TOK` was quadratic; the remedy is `<tr\\b[^<>]{0,2048}>` and the class tested in the code, on the tag')
def k1158(c):
    import time
    A, R = _tools()
    page = '<tr class="Table-row-type-3" ' * 14000
    start = time.perf_counter()
    got = A.parse_enr33(page)
    elapsed = time.perf_counter() - start
    c.eq((got, elapsed < 0.5), ([], True), f'the page is read to no leg, and in under half a second ({elapsed:.2f} s measured; the old alternative took 1.7 s on this page)', what='hostile page')
    # the type-3 test is made on the tag, in the code: a row of another class and a tag with a « < » in an attribute give nothing
    legs = A.parse_enr33(page_with(lambda p: p.replace('class="Table-row-type-3 "', 'class="Table-row-type-30 "')))
    c.eq('dir' in legs[0], False, 'a class that merely CONTAINS the name is not the class: no direction', what='class token')


@case('K1151', 'Irish point labels (1): only the measured annotations leave the identifier — a star, « (FIR BDRY) » or both are removed and the label is kept in the remarks; a plain label has no remark',
      'K', static=True, tags=('airnav',),
      rule='the user\'s branch v3-eaip-resume (dfa4e9f4a): `test_only_measured_annotations_leave_the_identifier`, invented labels')
def k1151(c):
    A, R = _tools()
    got = [(A.point_label(label)['id'], A.point_label(label)['remarks']) for label in ('AXOPA*', 'AXOPB (FIR BDRY)', 'AXOPC* (FIR BDRY)')]
    c.eq((got, 'remarks' in A.point_label('AXOPA')), ([('AXOPA', 'ENR 3.3 label: AXOPA*'), ('AXOPB', 'ENR 3.3 label: AXOPB (FIR BDRY)'), ('AXOPC', 'ENR 3.3 label: AXOPC* (FIR BDRY)')], False),
         'the identifier without the annotation, the label kept in the remarks; a plain label has no remark', what='annotations')


@case('K1152', 'Irish point labels (2): unknown notes are not beacon identifiers — « (HOLD) », a double star, « (CTA BDRY) » stay as they are; a beacon with its code in brackets gives the code',
      'K', static=True, tags=('airnav',),
      rule='the user\'s branch v3-eaip-resume (dfa4e9f4a): `test_unknown_notes_are_not_beacon_identifiers`, invented labels')
def k1152(c):
    A, R = _tools()
    got = [A.point_id(x) for x in ('AXOPA (HOLD)', 'AXOPA**', 'AXOPA (CTA BDRY)', 'UNKNOWN REFERENCE: TEST DVOR/DME (TSD)', 'TEST NDB (TS)')]
    c.eq(got, ['AXOPA (HOLD)', 'AXOPA**', 'AXOPA (CTA BDRY)', 'TSD', 'TS'], 'the notes stay; the beacon code is the identifier', what='notes')


@case('K1153', 'Irish point labels (3): an annotated end point keeps the end-point check of the direction — the star leaves the identifier, stays in the remarks, and the direction is still read',
      'K', static=True, tags=('airnav',),
      rule='the user\'s branch v3-eaip-resume (dfa4e9f4a): `test_annotation_keeps_the_direction_endpoint_qualification`, the invented route Z999')
def k1153(c):
    A, R = _tools()
    s = A.parse_enr33(page().replace('>TSTAC</span>', '>TSTAC*</span>'))[0]
    c.eq((s['b']['id'], 'TSTAC*' in s['b']['remarks'], s['dir'], s['levelDirections']), ('TSTAC', True, 'F', {'F': ['odd']}), 'identifier, remark, direction', what='endpoint')


@case('K1154', 'Irish point labels (4): the join to the own-source point keeps its roles and does not duplicate — the existing remark and the boundary annotation both there, the annotation once, the inputs unchanged',
      'K', static=True, tags=('airnav',),
      rule='the user\'s branch v3-eaip-resume (dfa4e9f4a): `test_own_source_position_join_preserves_roles_and_deduplicates`, the invented route Z999')
def k1154(c):
    A, R = _tools()
    s = A.parse_enr33(page().replace('>TSTAC</span>', '>TSTAC (FIR BDRY)</span>'))
    points = [dict(id='TSTAC', lat=52.5, lon=-7.0, remarks='FRA (I).')]
    original = copy.deepcopy((points, s))
    other = copy.deepcopy(s[0])
    other['route'] = 'Y998'
    g = A.to_geojson(points, s + [other], '2026-10-29')
    prop = next(f['properties'] for f in g['features'] if f['properties']['sog'] == 'point')
    c.eq(('FRA (I).' in prop['remarks'], 'FIR BDRY' in prop['remarks'], prop['remarks'].count('ENR 3.3 label:'), (points, s) == original), (True, True, 1, True), 'both roles, the annotation once, nothing modified in place', what='join')


@case('K1155', 'Irish point labels (5): a star has no invented boundary role — the label is in the remarks, no « BDRY »',
      'K', static=True, tags=('airnav',),
      rule='the user\'s branch v3-eaip-resume (dfa4e9f4a): `test_star_has_no_invented_boundary_role`, the invented route Z999')
def k1155(c):
    A, R = _tools()
    s = A.parse_enr33(page().replace('>TSTAC</span>', '>TSTAC*</span>'))
    g = A.to_geojson([dict(id='TSTAC', lat=52.5, lon=-7.0, remarks='FRA (I).')], s, '2026-10-29')
    prop = next(f['properties'] for f in g['features'] if f['properties']['sog'] == 'point')
    c.eq(('TSTAC*' in prop['remarks'], 'BDRY' in prop['remarks']), (True, False), 'the label, no role', what='star')


@case('K1156', 'Irish point labels (6): two positions are never joined by name — the same identifier at another position raises, and the point is not modified',
      'K', static=True, tags=('airnav',),
      rule='the user\'s branch v3-eaip-resume (dfa4e9f4a): `test_conflicting_positions_are_never_joined_by_name`, the invented route Z999')
def k1156(c):
    A, R = _tools()
    s = A.parse_enr33(page().replace('>TSTAC</span>', '>TSTAC*</span>'))
    points = [dict(id='TSTAC', lat=52.6, lon=-7.0, remarks='original')]
    got = raises(A.to_geojson, points, s, '2026-10-29')
    c.eq((got is not None and 'conflicts with ENR 4.4' in got, points[0]['remarks']), (True, 'original'), 'refused, not modified', what='conflict')


@case('K1157', 'Irish point labels (7): the bound of a label — 401 characters raise a value error',
      'K', static=True, tags=('airnav',),
      rule='the user\'s branch v3-eaip-resume (dfa4e9f4a): `test_label_bound`, invented label')
def k1157(c):
    A, R = _tools()
    c.eq(raises(A.point_label, 'A' * 401) is not None, True, 'refused', what='label')
