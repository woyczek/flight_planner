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


@case('K1158', 'Irish airway direction (15): a hostile page does not freeze the launcher — 400 KB of row tags that never close are refused in a fraction of a second (the alternative of the token regex was QUADRATIC on such a page: 1.7 s for 400 KB, about 34 s for the 8 MB that the reader allows, with the GIL held: the whole launcher stops; since SOG-0831 the parser is fed by blocks and refuses a tag left unfinished after 4 096 signs, `Refusal` bad-values); no direction comes out of it',
      'K', static=True, tags=('airnav',),
      rule='Security (2 Dec 2026): the alternative `segment` of `_TOK` was quadratic; the remedy is `<tr\\b[^<>]{0,2048}>` and the class tested in the code, on the tag; SOG-0831 (6 Dec 2026): a tag not finished after 4 096 signs is refused by the block feed of the HTML readers, so the page gives no leg because it is not read')
def k1158(c):
    import time
    A, R = _tools()
    page = '<tr class="Table-row-type-3" ' * 14000
    start = time.perf_counter()
    try:
        got = A.parse_enr33(page)
    except Exception as e:   # SOG-0831: the reader refuses the endless tag (`aip.common.Refusal`, a ValueError), no leg comes out of it
        got = f'{type(e).__name__}: {e}'
    elapsed = time.perf_counter() - start
    c.eq((got, elapsed < 0.5), ('Refusal: a tag of the page is not finished after 4096 signs', True), f'the page is refused (a tag never closed, not read to a leg), and in under half a second ({elapsed:.2f} s measured; the old alternative took 1.7 s on this page)', what='hostile page')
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


# ---------------------------------------------------------------------------------------------------------------------------------------------
# The published CEILINGS (« Highest usable level ») and the explicit MEA of the Irish legs (the user's branch v3-eaip-resume, 989c9ad32 and b79ce9ecd), on the invented route Z999.
# A ceiling is INCLUSIVE and is kept apart from the published column (`directionBands`); an MEA is kept apart from the published lower limit (`directionFloors`) and can only
# RAISE the floor that the engine uses (it takes the largest lower bound and the smallest upper bound). What is conditional, conflicting or unresolved leaves the direction unknown.
NOTE = '<acronym title="Highest usable level FL240 ">(2) </acronym>'


def band(p):
    A, R = _tools()
    return A.parse_enr33(p)[0]


def with_mea(value='9000 FT', paragraph=None):
    import re
    note = paragraph if paragraph is not None else '<p>MEA= <span class="Route-segment-MEA">' + value + '</span></p>'
    pattern = r'(<span[^>]*class="Route-segment-lower"[^>]*>[^<]*</span></td></tr></tbody></table></div>)'
    result, n = re.subn(pattern, lambda m: m[1] + note, page())
    assert n == 1
    return result


@case('K1181', 'Irish ceilings (1): an inclusive cap is distinct from the published column — the upper limit stays FL245, the cap FL240 is in `directionBands` (inclusive), with its evidence (reference, scope, value)',
      'K', static=True, tags=('airnav',),
      rule='the user\'s branch v3-eaip-resume (989c9ad32): `test_inclusive_cap_is_distinct_from_the_published_column`, the invented route Z999')
def k1181(c):
    s = band(page())
    n = s['directionEvidence']['notes'][0]
    c.eq(((s['lower'], s['upper']), s['directionBands'], (n['reference'], n['scope'], n['upperFt'])), ((7500, 24500), {'F': {'upper': 24000, 'upperExclusive': False}}, ('2', 'leg', 24000)), 'the column unchanged, the cap apart, its evidence', what='cap')


@case('K1182', 'Irish ceilings (2): a note of the whole leg applies to both published directions — and the engine accepts the metadata',
      'K', static=True, tags=('airnav',),
      rule='the user\'s branch v3-eaip-resume (989c9ad32): `test_whole_leg_cap_applies_to_both_published_directions`, the invented route Z999')
def k1182(c):
    _tools()
    from route_engine.directions import valid_metadata
    s = band(series(page(), 'Odd', 'Even'))
    c.eq((s['directionBands'], bool(valid_metadata(s))), ({f: {'upper': 24000, 'upperExclusive': False} for f in ('F', 'B')}, True), 'both directions, valid for the engine', what='both')


@case('K1183', 'Irish ceilings (3): the column of a note and the reversed header own the scope — a note in the forward series cell caps the forward direction only; the reversed arrows give the backward direction',
      'K', static=True, tags=('airnav',),
      rule='the user\'s branch v3-eaip-resume (989c9ad32): `test_direction_column_and_reversed_header_own_the_scope`, the invented route Z999')
def k1183(c):
    p = series(page(), 'Odd', 'Even').replace(NOTE, '')
    p = p.replace('<span>Odd<acronym', '<span>Odd' + NOTE + '<acronym')
    first = set(band(p)['directionBands'])
    second = set(band(p.replace('<th>↓</th><th>↑</th>', '<th>↑</th><th>↓</th>'))['directionBands'])
    c.eq((first, second), ({'F'}, {'B'}), 'forward, then backward when the arrows are swapped', what='scope')


@case('K1184', 'Irish ceilings (4): an unreferenced footer note is never applied — without the reference in the leg the direction stays and no cap is written',
      'K', static=True, tags=('airnav',),
      rule='the user\'s branch v3-eaip-resume (989c9ad32): `test_unreferenced_footer_is_never_applied`, the invented route Z999')
def k1184(c):
    s = band(page().replace(NOTE, ''))
    c.eq(('directionBands' in s, s['dir']), (False, 'F'), 'no cap, the direction kept', what='unreferenced')


@case('K1185', 'Irish ceilings (5): a visible reference resolves its own footer without a title — the cap is read, its source says « footer »',
      'K', static=True, tags=('airnav',),
      rule='the user\'s branch v3-eaip-resume (989c9ad32): `test_visible_reference_resolves_its_own_footer_without_a_title`, the invented route Z999')
def k1185(c):
    s = band(page().replace(NOTE, '<acronym>(2)</acronym>'))
    c.eq((s['directionBands']['F']['upper'], s['directionEvidence']['notes'][0]['source']), (24000, 'footer'), 'the cap from the footer', what='footer')


@case('K1186', 'Irish ceilings (6): an inline note stays explicit without a footer — the cap is read, its source says « inline-title »',
      'K', static=True, tags=('airnav',),
      rule='the user\'s branch v3-eaip-resume (989c9ad32): `test_inline_note_remains_explicit_without_a_footer`, the invented route Z999')
def k1186(c):
    import re
    s = band(re.sub(r'<tfoot>.*?</tfoot>', '', page(), flags=re.S))
    c.eq((s['directionBands']['F']['upper'], s['directionEvidence']['notes'][0]['source']), (24000, 'inline-title'), 'the cap from the title', what='inline')


@case('K1187', 'Irish ceilings (7): a condition, another wording, a text with no spaces and a title that disagrees with the footer leave the direction UNKNOWN — no direction, no cap, the reason says the note',
      'K', static=True, tags=('airnav',),
      rule='the user\'s branch v3-eaip-resume (989c9ad32): `test_conditions_and_disagreeing_definitions_stay_unknown`, the invented route Z999')
def k1187(c):
    got = []
    for p in (page().replace('Highest usable level FL240', 'Highest usable level FL240 if cleared'), page().replace('Highest usable level FL240', 'Maximum usable level FL240'),
              page().replace('Highest usable level FL240', 'HighestusablelevelFL240'), page().replace('title="Highest usable level FL240 "', 'title="Highest usable level FL090"')):
        s = band(p)
        got.append(('dir' in s, 'directionBands' in s, 'published-level-note' in s['directionUnread'][0]))
    c.eq(got, [(False, False, True)] * 4, 'unknown in the four cases', what='unknown')


@case('K1188', 'Irish ceilings (8): a duplicated definition is ambiguous — no direction',
      'K', static=True, tags=('airnav',),
      rule='the user\'s branch v3-eaip-resume (989c9ad32): `test_duplicate_definition_is_ambiguous`, the invented route Z999')
def k1188(c):
    import re
    p = page()
    record = re.search(r'<p[^>]*Route-segment-remark[^>]*>.*?</p>', p)[0]
    c.eq('dir' in band(p.replace(record, record + record)), False, 'unknown', what='duplicate')


@case('K1189', 'Irish ceilings (9): an unresolved reference is not a permission — no footer and a reference with no title: no direction',
      'K', static=True, tags=('airnav',),
      rule='the user\'s branch v3-eaip-resume (989c9ad32): `test_unresolved_reference_is_not_a_permission`, the invented route Z999')
def k1189(c):
    import re
    p = re.sub(r'<tfoot>.*?</tfoot>', '', page(), flags=re.S).replace(NOTE, '<acronym>(2)</acronym>')
    c.eq('dir' in band(p), False, 'unknown', what='unresolved')


@case('K1190', 'Irish ceilings (10): the same reference number does not cross tables — two routes with the same « (2) » have each their own cap (FL240, FL090)',
      'K', static=True, tags=('airnav',),
      rule='the user\'s branch v3-eaip-resume (989c9ad32): `test_same_reference_number_does_not_cross_tables`, the invented route Z999')
def k1190(c):
    A, R = _tools()
    p = page() + page().replace('Z999', 'Y998').replace('Highest usable level FL240', 'Highest usable level FL090')
    a, b = A.parse_enr33(p)
    c.eq((a['directionBands']['F']['upper'], b['directionBands']['F']['upper']), (24000, 9000), 'each its own', what='tables')


@case('K1191', 'Irish ceilings (11): an unknown column scope is refused — the note moved into the upper-limit cell: no direction',
      'K', static=True, tags=('airnav',),
      rule='the user\'s branch v3-eaip-resume (989c9ad32): `test_unknown_column_scope_is_refused`, the invented route Z999')
def k1191(c):
    import re
    p = page().replace(NOTE, '')
    upper = re.search(r'<span[^>]*class="Route-segment-upper"[^>]*>[^<]*</span>', p)[0]
    c.eq('dir' in band(p.replace(upper, upper + NOTE)), False, 'unknown', what='scope')


@case('K1192', 'Irish ceilings (12): a cap outside the published vertical band is refused — FL050 under the lower limit, FL250 over the upper limit: no direction, reason `inconsistent-published-level-note`',
      'K', static=True, tags=('airnav',),
      rule='the user\'s branch v3-eaip-resume (989c9ad32): `test_cap_outside_published_vertical_band_is_refused`, the invented route Z999')
def k1192(c):
    got = []
    for level in ('050', '250'):
        s = band(page().replace('Highest usable level FL240', 'Highest usable level FL' + level))
        got.append(('dir' in s, s['directionUnread']))
    c.eq(got, [(False, ['inconsistent-published-level-note'])] * 2, 'refused', what='outside')


@case('K1193', 'Irish ceilings (13): a deleted note does not restrict the visible leg — no cap',
      'K', static=True, tags=('airnav',),
      rule='the user\'s branch v3-eaip-resume (989c9ad32): `test_deleted_note_does_not_restrict_the_visible_leg`, the invented route Z999')
def k1193(c):
    p = page().replace(NOTE, NOTE.replace('<acronym ', '<acronym class="deleted" '))
    c.eq('directionBands' in band(p), False, 'no cap', what='deleted')


@case('K1194', 'Irish ceilings (14): a bad marker and an oversized content are never cut into limits — « (x) », a title of 401 characters: no direction',
      'K', static=True, tags=('airnav',),
      rule='the user\'s branch v3-eaip-resume (989c9ad32): `test_bad_marker_and_oversized_content_are_never_cut_into_limits`, the invented route Z999')
def k1194(c):
    got = ['dir' in band(p) for p in (page().replace(NOTE, NOTE.replace('(2)', '(x)')), page().replace('title="Highest usable level FL240 "', 'title="Highest usable level FL240 ' + 'x' * 401 + '"'))]
    c.eq(got, [False, False], 'unknown', what='bounds')


@case('K1195', 'Irish ceilings (15): the GeoJSON keeps the cap, and a note that fails keeps the unknown audit — complete when read, one unknown (and not complete) for a condition',
      'K', static=True, tags=('airnav',),
      rule='the user\'s branch v3-eaip-resume (989c9ad32): `test_geojson_keeps_the_cap_and_failed_notes_keep_unknown_audit`, the invented route Z999')
def k1195(c):
    A, R = _tools()
    p44 = (FIX / 'EI-ENR-4.4-extract.html').read_text(encoding='utf-8')
    g, _, _ = A.convert(p44, page(), '2026-10-29')
    prop = next(f['properties'] for f in g['features'] if f['properties']['sog'] == 'airway')
    first = (prop['directionBands']['F']['upper'], g['directionAudit']['complete'])
    g, _, _ = A.convert(p44, page().replace('Highest usable level FL240', 'Highest usable level FL240 when active'), '2026-10-29')
    c.eq((first, g['directionAudit']['unknown'], g['directionAudit']['complete']), ((24000, True), 1, False), 'kept; failed note: one unknown', what='export')


@case('K1196', 'Irish MEA (1): an MEA is not the airway lower limit — 5000 ft is kept in `directionFloors` while the column lower stays 7500; the evidence says MEA; no internal field leaks',
      'K', static=True, tags=('airnav',),
      rule='the user\'s branch v3-eaip-resume (b79ce9ecd): `test_mea_is_not_the_airway_lower_limit`, the invented route Z999')
def k1196(c):
    s = band(with_mea('5000 FT'))
    m = s['directionEvidence']['minima'][0]
    c.eq(((s['lower'], s['upper']), s['directionFloors'], (m['type'], m['minimumFt']), '_verticalBounds' in s), ((7500, 24500), {'F': 5000}, ('MEA', 5000), False), 'apart from the column', what='mea')


@case('K1197', 'Irish MEA (2): a higher MEA is retained without overwriting the column — the lower stays 7500, the floor is 9000, the cap stays FL240',
      'K', static=True, tags=('airnav',),
      rule='the user\'s branch v3-eaip-resume (b79ce9ecd): `test_higher_mea_is_retained_without_overwriting_the_column`, the invented route Z999')
def k1197(c):
    s = band(with_mea())
    c.eq((s['lower'], s['directionFloors']['F'], s['directionBands']['F']['upper']), (7500, 9000, 24000), 'the three apart', what='higher')


@case('K1198', 'Irish MEA (3): an MEA applies only to the published directions — both when the two are published, the backward one only when only that one is',
      'K', static=True, tags=('airnav',),
      rule='the user\'s branch v3-eaip-resume (b79ce9ecd): `test_mea_applies_only_to_published_directions`, the invented route Z999')
def k1198(c):
    c.eq((band(series(with_mea(), 'Odd', 'Even'))['directionFloors'], band(series(with_mea(), '', 'Even'))['directionFloors']), ({'F': 9000, 'B': 9000}, {'B': 9000}), 'by published direction', what='directions')


@case('K1199', 'Irish MEA (4): unknown units, conditions and numbers stay unknown — no unit, metres, a flight level, a height above the ground, a condition, negative, zero, over 100,000, letter O: no direction, no floor',
      'K', static=True, tags=('airnav',),
      rule='the user\'s branch v3-eaip-resume (b79ce9ecd): `test_unknown_units_conditions_and_numbers_remain_unknown`, the invented route Z999')
def k1199(c):
    values = ('5000', '5000 M', 'FL050', '5000 FT AGL', '5000 FT WHEN ACTIVE', '-5000 FT', '0 FT', '100001 FT', '5OOO FT')
    got = {v: ('dir' in band(with_mea(v)), 'directionFloors' in band(with_mea(v))) for v in values}
    c.eq(got, {v: (False, False) for v in values}, 'nine values, none read', what='units')


@case('K1200', 'Irish MEA (5): the native role and the printed label are BOTH required — a label with no native role, and a role with no printed label: no direction',
      'K', static=True, tags=('airnav',),
      rule='the user\'s branch v3-eaip-resume (b79ce9ecd): `test_native_role_and_printed_label_are_both_required`, the invented route Z999')
def k1200(c):
    got = ['dir' in band(with_mea(paragraph=x)) for x in ('<p>MEA= <span>9000 FT</span></p>', '<p><span class="Route-segment-MEA">9000 FT</span></p>')]
    c.eq(got, [False, False], 'unknown', what='roles')


@case('K1201', 'Irish MEA (6): a wrong header or column does not supply a minimum — another heading for the column, or the MEA put in another cell: no direction',
      'K', static=True, tags=('airnav',),
      rule='the user\'s branch v3-eaip-resume (b79ce9ecd): `test_wrong_header_or_column_does_not_supply_a_minimum`, the invented route Z999')
def k1201(c):
    import re
    p, n = re.subn(r'Upper and Lower limits\s+MEA', 'Other data', with_mea())
    paragraph = '<p>MEA= <span class="Route-segment-MEA">9000 FT</span></p>'
    q = page().replace('<td><p id=', '<td>' + paragraph + '<p id=', 1)
    c.eq((n, 'dir' in band(p), 'dir' in band(q)), (1, False, False), 'unknown in both', what='column')


@case('K1202', 'Irish MEA (7): an MEA above the column or the referenced cap is refused — 24,200 ft (above the cap FL240) and 25,000 ft: no direction, reason `published-MEA:`',
      'K', static=True, tags=('airnav',),
      rule='the user\'s branch v3-eaip-resume (b79ce9ecd): `test_mea_above_column_or_referenced_cap_is_refused`, the invented route Z999')
def k1202(c):
    got = []
    for value in ('24200 FT', '25000 FT'):
        s = band(with_mea(value))
        got.append(('dir' in s, 'published-MEA:' in s['directionUnread'][0]))
    c.eq(got, [(False, True)] * 2, 'refused', what='above')


@case('K1203', 'Irish MEA (8): duplicate fields and extra text are not flattened — the MEA twice, a sentence after it: no direction',
      'K', static=True, tags=('airnav',),
      rule='the user\'s branch v3-eaip-resume (b79ce9ecd): `test_duplicate_fields_and_extra_text_are_not_flattened`, the invented route Z999')
def k1203(c):
    para = '<p>MEA= <span class="Route-segment-MEA">9000 FT</span></p>'
    got = ['dir' in band(with_mea(paragraph=x)) for x in (para + para, para + 'temporary condition')]
    c.eq(got, [False, False], 'unknown', what='duplicate')


@case('K1204', 'Irish MEA (9): a minimum does not leak to another route — the same page twice with another route name: the floor is on the first only',
      'K', static=True, tags=('airnav',),
      rule='the user\'s branch v3-eaip-resume (b79ce9ecd): `test_minimum_does_not_leak_to_another_route`, the invented route Z999')
def k1204(c):
    A, R = _tools()
    a, b = A.parse_enr33(with_mea('5000 FT') + page().replace('Z999', 'Y998'))
    c.eq((a['directionFloors'], 'directionFloors' in b), ({'F': 5000}, False), 'no leak', what='leak')


@case('K1205', 'Irish MEA (10): nested markup is read until the owning span closes — bold or a span inside is read, a trailing condition after the span is not',
      'K', static=True, tags=('airnav',),
      rule='the user\'s branch v3-eaip-resume (b79ce9ecd): `test_nested_markup_is_read_until_the_owning_span_closes`, the invented route Z999')
def k1205(c):
    first = band(with_mea('<b>9000</b> FT'))['directionFloors']
    second = band(with_mea('<span>9000</span> FT'))['directionFloors']
    c.eq((first, second, 'dir' in band(with_mea('<span>9000 FT</span> WHEN ACTIVE'))), ({'F': 9000}, {'F': 9000}, False), 'read, read, refused', what='nested')


@case('K1206', 'Irish MEA (11): deleted data does not create a floor — a deleted paragraph leaves the direction and no floor; a deleted value inside is unknown',
      'K', static=True, tags=('airnav',),
      rule='the user\'s branch v3-eaip-resume (b79ce9ecd): `test_deleted_data_does_not_create_a_floor`, the invented route Z999')
def k1206(c):
    s = band(with_mea(paragraph='<p class="deleted">MEA= <span class="Route-segment-MEA">9000 FT</span></p>'))
    t = band(with_mea(paragraph='<p>MEA= <span class="Route-segment-MEA deleted">9000 FT</span></p>'))
    c.eq((s['dir'], 'directionFloors' in s, 'dir' in t), ('F', False, False), 'deleted', what='deleted')


@case('K1207', 'Irish MEA (12): the vertical bounds must match the constructed leg — a cell whose bounds the reader cannot tie to the leg (another quoting of the class): no direction, `unmatched-vertical-bounds`',
      'K', static=True, tags=('airnav',),
      rule='the user\'s branch v3-eaip-resume (b79ce9ecd): `test_vertical_bounds_must_match_the_constructed_edge`, the invented route Z999')
def k1207(c):
    s = band(with_mea().replace('class="Route-segment-upper"', "class='Route-segment-upper'"))
    c.eq(('dir' in s, s['directionUnread']), (False, ['unmatched-vertical-bounds']), 'refused', what='bounds')


@case('K1208', 'Irish MEA (13): the serialized export keeps the minimum and the maximum — the floor 9000, the cap 24000, the lower 7500, valid for the engine, the audit complete',
      'K', static=True, tags=('airnav',),
      rule='the user\'s branch v3-eaip-resume (b79ce9ecd): `test_serialized_export_preserves_minimum_and_maximum`, the invented route Z999')
def k1208(c):
    import json
    A, R = _tools()
    from route_engine.directions import valid_metadata
    p44 = (FIX / 'EI-ENR-4.4-extract.html').read_text(encoding='utf-8')
    g, _, _ = A.convert(p44, with_mea(), '2026-10-29')
    g = json.loads(json.dumps(g, allow_nan=False))
    prop = next(f['properties'] for f in g['features'] if f['properties']['sog'] == 'airway')
    c.eq((prop['directionFloors'], prop['directionBands']['F']['upper'], prop['lower'], bool(valid_metadata(prop)), g['directionAudit']['complete']), ({'F': 9000}, 24000, 7500, True, True), 'kept through the JSON', what='export')


@case('K1209', 'Irish MEA (14): an unread MEA cannot keep a complete direction audit — metres: one unknown, not complete',
      'K', static=True, tags=('airnav',),
      rule='the user\'s branch v3-eaip-resume (b79ce9ecd): `test_unread_mea_cannot_keep_a_complete_direction_audit`, the invented route Z999')
def k1209(c):
    A, R = _tools()
    p44 = (FIX / 'EI-ENR-4.4-extract.html').read_text(encoding='utf-8')
    g, _, _ = A.convert(p44, with_mea('9000 M'), '2026-10-29')
    c.eq((g['directionAudit']['complete'], g['directionAudit']['unknown']), (False, 1), 'not complete', what='audit')


@case('K1210', 'Irish ceilings and the engine (1): a published ceiling CHANGES the verdict — on the invented leg (column FL075 to FL245, even series forward) with the cap FL230: FL220 is open and FL240 is closed, whereas without the cap FL240 is open; the engine takes the smallest of the two upper bounds',
      'K', static=True, tags=('airnav', 'airway-permissions'),
      rule='SOG-0770 / the user\'s branch v3-eaip-resume (989c9ad32): the cap enters `airway_permissions.orient` (`highs`: `upper` of the leg and `directionBands.upper`), the test of the level of the graph is `Nav.level`')
def k1210(c):
    A, R = _tools()
    from route_engine import airway_permissions as AP, engine as E

    def open_at(page_text, level):
        leg = A.parse_enr33(page_text)[0]
        return E.Nav.level(AP.orient(AP.record(leg, 1, 2, 33.0, 'ie', '2026-10-29'), 'F'), level)
    even = series(page(), 'Even', '')
    capped = even.replace('FL240', 'FL230')
    c.eq(((open_at(capped, 220), open_at(capped, 240)), (open_at(even.replace(NOTE, ''), 220), open_at(even.replace(NOTE, ''), 240))), ((True, False), (True, True)),
         'with the cap FL230: FL220 open, FL240 closed; without a cap (the reader before): both open', what='ceiling')


@case('K1211', 'Irish MEA and the engine (2): an MEA can only RAISE the floor — 5000 ft under the column lower limit (7500) changes nothing (FL070 stays closed, FL090 open); 11000 ft above it closes FL090 and keeps FL110 open (odd series)',
      'K', static=True, tags=('airnav', 'airway-permissions'),
      rule='the user\'s branch v3-eaip-resume (b79ce9ecd): « une MEA ne peut qu\'élever le plancher » — `orient` takes the largest of `lower`, `directionFloors` and the band; the test of the level is `Nav.level`')
def k1211(c):
    A, R = _tools()
    from route_engine import airway_permissions as AP, engine as E

    def open_at(page_text, level):
        leg = A.parse_enr33(page_text)[0]
        return E.Nav.level(AP.orient(AP.record(leg, 1, 2, 33.0, 'ie', '2026-10-29'), 'F'), level)
    low, high = with_mea('5000 FT'), with_mea('11000 FT')
    c.eq(((open_at(low, 70), open_at(low, 90)), (open_at(high, 90), open_at(high, 110))), ((False, True), (False, True)), 'a lower MEA changes nothing; a higher one raises the floor', what='floor')


@case('K1215', 'Irish ENR notes (4): a page of notes that are never closed does not freeze the launcher — 500 rows of 20 cells, each with an « acronym » that no tag closes (about 300 KB), is read in a fraction of a second and no note stays open after its row (the list of the open captures was walked at EVERY text and grew with every cell: 5.5 s for this page, hours for the 8 MB allowed, `re` and the parser holding the GIL); at most 16 notes open at once',
      'K', static=True, tags=('airnav',),
      rule='Security (2 Dec 2026): `_note_captures` was emptied only when the closing tag matched; the remedy: the end of a cell, a row or a table closes what was opened inside, and more than 16 open notes raise')
def k1215(c):
    import time
    A, R = _tools()
    import aip_html_series
    cell = '<td><acronym title="x">a</td>'
    page = '<table class="ENR-table" id="Z999"><tbody>' + ('<tr class="Table-row-type-3">' + cell * 20 + '</tr>') * 500 + '</tbody></table>'
    start = time.perf_counter()
    tables = aip_html_series._Tables(page, {'ENR-table'})
    elapsed = time.perf_counter() - start
    c.eq((len(tables._note_captures), elapsed < 0.5), (0, True), f'no note left open, in under half a second ({elapsed:.2f} s measured; 5.5 s before the remedy)', what='unclosed notes')
    # the bound on the notes open at the same time: one cell with nested unclosed acronyms
    nested = '<table class="ENR-table" id="Z999"><tbody><tr><td>' + '<acronym title="x">a' * 40 + '</td></tr></tbody></table>'
    try:
        aip_html_series._Tables(nested, {'ENR-table'})
        got = 'read'
    except ValueError as e:
        got = str(e)
    c.eq(got, 'too many open ENR notes', 'forty notes open at once in a cell: refused', what='open bound')


@case('K1212', 'Irish level notes (3): the converter marks the file as read WITH the level notes — `levelNotes` with the numbers of ceilings and of minima read (the invented route: one ceiling, no minimum; with its MEA: one of each), 0 and 0 when the page has none; this is the mark that the second line of the gain looks for',
      'K', static=True, tags=('airnav',),
      rule='SOG-0777 (the ergonomist, 2 Dec 2026): the second line `piece` of the same source; the mark is written by the converter, read by `piece_present` and by the download')
def k1212(c):
    A, R = _tools()
    p44 = (FIX / 'EI-ENR-4.4-extract.html').read_text(encoding='utf-8')
    got = [A.convert(p44, p, '2026-10-29')[0].get('levelNotes') for p in (page(), with_mea('5000 FT'), page().replace(NOTE, ''))]
    c.eq(got, [{'ceilings': 1, 'minima': 0}, {'ceilings': 1, 'minima': 1}, {'ceilings': 0, 'minima': 0}], 'the numbers read, 0 and 0 when none', what='mark')
