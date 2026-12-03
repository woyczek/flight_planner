"""Area K - four PURE readers of procedure and VFR documents, on INVENTED rows (`tools/proc_inline_tab.py`, `tools/proc_serial_positions.py`, `tools/proc_point_table.py`, `tools/vfr_report_labels.py`; the user's branch v3-eaip-resume, 2 December 2026).

Each reader takes bounded text rows (or the boxes of the characters of one page) and returns what is PRINTED — nothing is inferred: a doubtful row refuses its whole table, an unread cell stays unread, a position is never made up. The serial table, its positions and the coordinate tables are wired by `tools/proc_serial_read.py` (cases K1260-K1264); the VFR labels are not yet wired. These cases are the contract of the readers.

Rules covered
  * K1079–K1086 the serial coding table whose first IF row carries the procedure designator (`proc_inline_tab.parse`): exact cells, empty cells displaced by the glyph order, a bad row refuses its whole procedure, the kind is not invented, blocks are independent, bounds, no course is inferred.
  * K1087–K1090 its variant on the physical cells (`parse_cells`); K1091–K1093 the measure of the thirteen columns from the characters of a page (`proc_serial_positions`): invariance by translation, a hyphen decoded only when the native flags prove it, malformed positions refused.
  * K1094–K1102 the explicit coordinate tables (`proc_point_table.read`); K1103–K1110 the visible reporting-point labels of a VFR chart (`vfr_report_labels.read`).
"""
import sys

from lib import ROOT, case

HEADER = ['INVENTED STANDARD ARRIVAL RWY 27',
          'Serial number Route Path descriptor Waypoint name Flyover Course Magnetic variation Distance Turn direction Altitude Speed Remarks NAV SPEC']
ROWS = ['010 AXOPA 9Z IF AXOPA -- 6°W - -- - -',
        '020 TF AXOPB - 6°W 8.5 083° - +7000 - -', '(077.0°T)',
        '030 TF AXOPC -6 ° W 1 1 . 2 R 084° -FL140 -210 IAF', '(078.0°T)', 'RNAV 1']


def _tools():
    tools = str(ROOT / 'tools')
    if tools not in sys.path:
        sys.path.insert(0, tools)
    import proc_inline_tab as R
    import proc_point_table as P
    import proc_serial_positions as S
    import vfr_report_labels as V
    return R, P, S, V


def parse(R, rows=ROWS, header=HEADER, **kw):
    return R.parse(header + rows, **kw)


def native_rows():
    return [['010', 'AXOPA 9Z', 'IF', 'AXOPA', '-', '-', '6°W', '-', '-', '-', '-', '-', ''],
            ['020', '', 'TF', 'AXOPB', '-', '083° (077.0°T)', '6°W', '8.5', 'R', '+7000', '-210', 'IAF', 'RNAV 1']]


def native_payload(S):
    chars = []

    def line(value, x, y):
        start = x - 2 * len(value)
        for i, ch in enumerate(value):
            chars.append({'text': ch, 'bbox': [start + 4 * i, y - 3, start + 4 * i + 3, y + 3]})
    for j, label in enumerate(S.LABELS):
        line(label, 50 + 45 * j, 500)
    for i, row in enumerate(native_rows()):
        for j, text in enumerate(row):
            if j == 5 and ' ' in text:
                a, b = text.split(' ', 1)
                line(a, 50 + 45 * j, 450 - 30 * i)
                line(b, 50 + 45 * j, 439 - 30 * i)
            else:
                line(text, 50 + 45 * j, 450 - 30 * i)
    return {'schema': 1, 'chars': chars}


@case('K1079', 'Inline coding tables (1): the exact published cells — the designator in the first IF row, the course pair on two lines, a signed speed, a level constraint, the turn, the remark — and no position (the waypoint list that prints it is another document)',
      'K', static=True, tags=('procedure-readers',),
      rule='the user\'s branch v3-eaip-resume (901abde1b): `test_exact_published_cells`, invented rows')
def k1079(c):
    R, P, S, V = _tools()
    r = parse(R)
    t = r['tables'][0]
    a, b, d = t['legs']
    c.eq((r['warnings'], len(r['tables']), (t['name'], t['kind'], t['runways']), t['navigationSpecifications']), ([], 1, ('AXOPA 9Z', 'STAR', ['27']), ['RNAV 1']), 'one table, its name and kind and runway, the navigation specification printed', what='table')
    c.eq(((a['nm'], a['crs'], a['alt']), (b['nm'], b['crs'], b['true'], b['magneticVariation']), b['alt']), ((None, None, None), (8.5, 83., 77., -6.), {'type': 'min', 'ft': 7000}), 'the IF row has no distance, course or level; the next leg carries its printed values and its level constraint', what='legs')
    c.eq((d['nm'], d['turn'], d['kt'], d['alt'], d['speed'], 'IAF' in d['remark'], d['lat'], d['lon']), (11.2, 'R', 210, {'type': 'max', 'ft': 14000}, {'type': 'max', 'kt': 210}, True, None, None), 'the third leg: a distance read through its split glyphs, a turn, a maximum level and speed, the role in the remark, no latitude, no longitude', what='third')


@case('K1080', 'Inline coding tables (2): empty cells displaced by the glyph order stay empty — nothing is supplied from another row',
      'K', static=True, tags=('procedure-readers',),
      rule='the user\'s branch v3-eaip-resume (901abde1b): `test_empty_cells_moved_by_glyph_order`, invented rows')
def k1080(c):
    R, P, S, V = _tools()
    r = parse(R, ROWS[:1] + ['020 TF AXOPB -- - - 083° 6°W 8.5 R', '(077.0°T)'])
    leg = r['tables'][0]['legs'][1]
    c.eq((r['warnings'], (leg['nm'], leg['turn']), leg['alt'], leg['kt']), ([], (8.5, 'R'), None, None), 'the distance and the turn are read, the level and the speed stay empty', what='displaced')


@case('K1081', 'Inline coding tables (3): a row that is not read exactly refuses the WHOLE procedure — a serial out of order, a course out of range, a distance that is not a number, an unknown level, an unsigned speed, an unknown path terminator',
      'K', static=True, tags=('procedure-readers',),
      rule='the user\'s branch v3-eaip-resume (901abde1b): `test_bad_rows_refuse_entire_procedure`, invented rows')
def k1081(c):
    R, P, S, V = _tools()
    got = {}
    for old, new in [('020', '040'), ('083°', '999°'), ('8.5', 'NaN'), ('+7000', 'strange'), ('-210', '210'), ('030 TF', '030 QQ')]:
        r = parse(R, [x.replace(old, new) for x in ROWS])
        got[new] = (r['tables'], bool(r['warnings']))
    c.eq(got, {new: ([], True) for new in ('040', '999°', 'NaN', 'strange', '210', '030 QQ')}, 'no table is kept, each refusal says so', what='refused')


@case('K1082', 'Inline coding tables (4): the procedure kind is never invented — a heading that names neither SID nor STAR gives nothing, a hint of the caller gives the kind, a hint that contradicts the heading gives nothing',
      'K', static=True, tags=('procedure-readers',),
      rule='the user\'s branch v3-eaip-resume (901abde1b): `test_kind_not_invented`, invented rows')
def k1082(c):
    R, P, S, V = _tools()
    h = HEADER.copy()
    h[0] = 'INVENTED CODING RWY 27'
    c.eq((parse(R, header=h)['tables'], parse(R, header=h, kind_hint='SID')['tables'][0]['kind'], parse(R, kind_hint='SID')['tables']), ([], 'SID', []), 'no kind without a heading or a hint; the hint gives it; a contradicting hint refuses', what='kind')


@case('K1083', 'Inline coding tables (5): a second procedure on the page is read on its own',
      'K', static=True, tags=('procedure-readers',),
      rule='the user\'s branch v3-eaip-resume (901abde1b): `test_second_block_is_independent`, invented rows')
def k1083(c):
    R, P, S, V = _tools()
    got = parse(R, ROWS + ['010 AXOPD 8B IF AXOPD -- 6°W - -- - -', '020 TF AXOPE - 6°W 2.0 090° - - - -', '(084.0°T)'])
    c.eq([len(t['legs']) for t in got['tables']], [3, 2], 'two tables, three and two legs', what='blocks')


@case('K1084', 'Inline coding tables (6): a leg with no procedure above it never becomes a remark — the table is refused',
      'K', static=True, tags=('procedure-readers',),
      rule='the user\'s branch v3-eaip-resume (901abde1b): `test_orphan_leg_never_becomes_a_remark`, invented rows')
def k1084(c):
    R, P, S, V = _tools()
    c.eq(parse(R, ROWS + ['TF AXOPD 6.0'])['tables'], [], 'an orphan coding row refuses the procedure', what='orphan')


@case('K1085', 'Inline coding tables (7): the bounds and the malformed inputs — nothing, a list of nothing, ten thousand rows and one, a row of a million characters: not detected, no table',
      'K', static=True, tags=('procedure-readers',),
      rule='the user\'s branch v3-eaip-resume (901abde1b): `test_bounds_and_malformed_inputs`, invented rows')
def k1085(c):
    R, P, S, V = _tools()
    got = [(R.detect(rows), R.parse(rows)['tables']) for rows in [None, [None], ['x'] * 10001, ['x' * 1000001]]]
    c.eq(got, [(False, [])] * 4, 'each is refused by detect and gives no table', what='bounds')


@case('K1086', 'Inline coding tables (8): a missing or a doubled course (true) is never inferred — the procedure is refused',
      'K', static=True, tags=('procedure-readers',),
      rule='the user\'s branch v3-eaip-resume (901abde1b): `test_no_course_or_multiple_course_is_not_inferred`, invented rows')
def k1086(c):
    R, P, S, V = _tools()
    got = [parse(R, rows)['tables'] for rows in ([r for r in ROWS if r != '(077.0°T)'], ROWS + ['(078.0°T)'])]
    c.eq(got, [[], []], 'without the true course, and with two: no table', what='course')


@case('K1087', 'Native coding cells (1): the physical cells keep their source and all the published fields — the whole row as printed, the level and the speed as constraints, no position',
      'K', static=True, tags=('procedure-readers',),
      rule='the user\'s branch v3-eaip-resume (901abde1b): `test_cells_keep_source_and_all_published_fields`, invented cells')
def k1087(c):
    R, P, S, V = _tools()
    rows = native_rows()
    r = R.parse_cells(rows, 'STAR', ['27'])
    t = r['tables'][0]
    b = t['legs'][1]
    c.eq((r['warnings'], t['navigationSpecifications'], (b['nm'], b['turn'], b['alt'], b['speed']), b['sourceCells'] == rows[1], b['lat']),
         ([], ['RNAV1'], (8.5, 'R', {'type': 'min', 'ft': 7000}, {'type': 'max', 'kt': 210}), True, None), 'no warning; the specification; the cells read; the raw cells kept; no latitude', what='cells')


@case('K1088', 'Native coding cells (2): an unknown glyph or a missing cell refuses the whole block — an unknown glyph in a level, a speed with no sign, a path terminator that is not one, an empty waypoint, a course with no true course, a row with one cell short',
      'K', static=True, tags=('procedure-readers',),
      rule='the user\'s branch v3-eaip-resume (901abde1b): `test_glyph_or_missing_cell_rejects_whole_block`, invented cells')
def k1088(c):
    R, P, S, V = _tools()
    got = []
    for col, value in [(9, '￾'), (10, '210'), (2, 'TTF'), (3, ''), (5, '083°')]:
        rows = native_rows()
        rows[1][col] = value
        got.append(R.parse_cells(rows, 'STAR')['tables'])
    got.append(R.parse_cells([native_rows()[0], native_rows()[1][:-1]], 'STAR')['tables'])
    c.eq(got, [[]] * 6, 'no table in any of the six cases', what='refused')


@case('K1089', 'Native coding cells (3): only the typed cells are compacted — spaces inside a serial, a name, a terminator or a distance are the glyphs of the font; a remark is never compacted',
      'K', static=True, tags=('procedure-readers',),
      rule='the user\'s branch v3-eaip-resume (901abde1b): `test_only_typed_cells_compact_spaces`, invented cells')
def k1089(c):
    R, P, S, V = _tools()
    rows = native_rows()
    rows[0][0], rows[0][1], rows[1][2], rows[1][7] = '0 1 0', 'A X O P A 9 Z', 'T F', '8 . 5'
    c.eq(R.parse_cells(rows, 'STAR')['tables'][0]['legs'][1]['nm'], 8.5, 'the distance 8 . 5 is 8.5', what='compact')


@case('K1090', 'Native coding cells (4): an orphan row, a kind that is not SID or STAR, a runway that is not one, a table over the bound: refused',
      'K', static=True, tags=('procedure-readers',),
      rule='the user\'s branch v3-eaip-resume (901abde1b): `test_bound_and_orphan`, invented cells')
def k1090(c):
    R, P, S, V = _tools()
    c.ok(bool(R.parse_cells(native_rows()[1:], 'STAR')['warnings']), '', 'a row with no named first row is said orphan')
    got = [R.parse_cells(rows, kind, rwy)['tables'] for rows, kind, rwy in [(None, 'STAR', []), ([], 'APP', []), ([], 'SID', ['bad']), ([['x'] * 13] * 10001, 'STAR', [])]]
    c.eq(got, [[]] * 4, 'no table', what='refused')


@case('K1091', 'Native positions (1): the thirteen columns are MEASURED from their English headings — no constant of the page — and the result does not change when the whole page is moved',
      'K', static=True, tags=('procedure-readers',),
      rule='the user\'s branch v3-eaip-resume (901abde1b): `test_header_measures_columns_without_page_constants`, invented boxes')
def k1091(c):
    R, P, S, V = _tools()
    payload = native_payload(S)
    rows = S.cells(payload)
    for ch in payload['chars']:
        ch['bbox'] = [ch['bbox'][0] + 100, ch['bbox'][1] + 80, ch['bbox'][2] + 100, ch['bbox'][3] + 80]
    c.eq((rows == native_rows(), S.cells(payload) == rows, len(R.parse_cells(rows, 'STAR', ['27'])['tables'])), (True, True, 1), 'the cells read are the cells drawn; the same after a translation; the table is read', what='columns')


@case('K1092', 'Native positions (2): only a native hyphen PROVEN by the library is decoded — the replacement character with IsHyphen 1, unicode 2 and not generated; any other combination, any other value, a boolean in place of a number: kept as it is',
      'K', static=True, tags=('procedure-readers',),
      rule='the user\'s branch v3-eaip-resume (901abde1b, 909c2dccc): `test_only_a_proven_native_hyphen_is_decoded`, invented flags')
def k1092(c):
    R, P, S, V = _tools()
    got = [S.native_character('￾', 1, 2, 0)] + [S.native_character('￾', *flags) for flags in [(0, 2, 0), (-1, 2, 0), (1, 0, 0), (1, 2, 1), (True, 2, 0)]] + [S.native_character('?', 1, 2, 0)]
    c.eq(got, ['-'] + ['￾'] * 5 + ['?'], 'the hyphen only for the exact combination', what='hyphen')


@case('K1093', 'Native positions (3): bad positions are refused — no character, a box with a number that is not finite, an inverted box, a page of more than fifty thousand characters',
      'K', static=True, tags=('procedure-readers',),
      rule='the user\'s branch v3-eaip-resume (901abde1b): `test_bad_positions_are_refused`, invented boxes')
def k1093(c):
    R, P, S, V = _tools()
    got = []
    for payload in [{'schema': 1, 'chars': []}, {'schema': 1, 'chars': [{'text': 'x', 'bbox': [0, 0, float('nan'), 1]}]}, {'schema': 1, 'chars': [{'text': 'x', 'bbox': [2, 0, 1, 1]}]}, {'schema': 1, 'chars': [{}] * 50001}]:
        try:
            S.cells(payload)
            got.append('read')
        except (ValueError, StopIteration):
            got.append('refused')
    c.eq(got, ['refused'] * 4, 'each is refused with a value error', what='positions')


@case('K1094', 'Coordinate tables (1): every row beneath the heading is retained — a named fix, a point described by a bearing and a distance (with no identifier made up), a navaid, a runway end — with its role and its printed precision',
      'K', static=True, tags=('procedure-readers',),
      rule='the user\'s branch v3-eaip-resume (3887e92c8): `test_named_and_described_points_are_all_retained`, invented rows')
def k1094(c):
    R, P, S, V = _tools()
    r = P.read(['Fix/Point Coordinates', 'AXOPA 420000.0N 0110000.0E', 'BRG 123.45° Q / 2.0 QQQ 420100.0N 0110100.0E', 'Q NDB 420200.0N 0110200.0E', 'DER 2 7 420300.0N 0110300.0E',
                'T EMPORARY RESERVED AREAS (TRA)', 'TRA text not a point'])
    c.eq((r['complete'], len(r['points']), r['points'][0]['datum'], [p['id'] for p in r['points']], [p['role'] for p in r['points']], r['points'][1]['label'], r['points'][1]['precisionSec']),
         (True, 4, None, ['AXOPA', None, 'Q', None], ['point', 'bearing-distance-point', 'navaid', 'runway-departure-end'], 'BRG 123.45° Q / 2.0 QQQ', [.1, .1]), 'four rows, the datum unknown, the identifiers only where printed, the roles, the label and the precision; the following section is not read', what='points')


@case('K1095', 'Coordinate tables (2): symbols and split digits — degrees, minutes and seconds with their marks, digits cut by a space, a decimal point',
      'K', static=True, tags=('procedure-readers',),
      rule='the user\'s branch v3-eaip-resume (3887e92c8): `test_symbol_coordinates_and_split_digits`, invented rows')
def k1095(c):
    R, P, S, V = _tools()
    p = P.read(['Fix/Point Coordinates', 'AXOPA – description 42°01\'02.3"N 011°0 4\'05.67"E'])['points'][0]
    c.eq((p['id'], round(p['lat'] - (42 + 1 / 60 + 2.3 / 3600), 9), round(p['lon'] - (11 + 4 / 60 + 5.67 / 3600), 9), p['precisionSec']), ('AXOPA', 0.0, 0.0, [.1, .01]), 'the identifier, the two values and the precision', what='symbols')


@case('K1096', 'Coordinate tables (3): every hemisphere and the named VFR points — a decimal comma, south and west, a heading of reporting points, a label that is not an identifier, the remark kept',
      'K', static=True, tags=('procedure-readers',),
      rule='the user\'s branch v3-eaip-resume (3887e92c8): `test_global_hemispheres_and_named_vfr_points`, invented rows')
def k1096(c):
    R, P, S, V = _tools()
    p = P.read(['VFR Reporting points', 'NORTH LAKE 420102,3S 0110405,6W Mandatory report'])['points'][0]
    c.eq((p['lat'] < 0, p['lon'] < 0, p['id'], p['label'], p['remarks'], p['reportingPoint']), (True, True, None, 'NORTH LAKE', 'Mandatory report', True), 'south and west, no identifier, the label and the remark, a reporting point by its heading', what='hemispheres')


@case('K1097', 'Coordinate tables (4): a beacon that a description refers to is NOT the identity of the point — the first row is the beacon, the second is the fix and keeps its own position',
      'K', static=True, tags=('procedure-readers',),
      rule='the user\'s branch v3-eaip-resume (3887e92c8): `test_referenced_beacon_is_not_the_point_identity`, invented rows')
def k1097(c):
    R, P, S, V = _tools()
    r = P.read(['Fix/Point Coordinates', 'QQQ VORDME 420000N 0110000E', 'AXOPA – BRG 123.45° / 2.0NM QQQ 420100N 0110100E'])
    c.eq((r['complete'], [p['id'] for p in r['points']], r['points'][0]['lat'] != r['points'][1]['lat']), (True, ['QQQ', 'AXOPA'], True), 'the two identifiers, two positions', what='beacon')


@case('K1098', 'Coordinate tables (5): an invalid or partial row refuses the WHOLE table — minutes out of range, seconds out of range, a latitude over 90, a longitude over 180, a sign, an extra digit, no coordinate',
      'K', static=True, tags=('procedure-readers',),
      rule='the user\'s branch v3-eaip-resume (3887e92c8): `test_invalid_or_partial_row_refuses_whole_table`, invented rows')
def k1098(c):
    R, P, S, V = _tools()
    got = {}
    for row in ['AXOPB 426000N 0110000E', 'AXOPB 420060N 0110000E', 'AXOPB 900001N 0110000E', 'AXOPB 420000N 1800001E', 'AXOPB -420000N 0110000E', 'AXOPB 9420000N 0110000E', 'AXOPB unknown coordinate']:
        r = P.read(['Fix/Point Coordinates', 'AXOPA 420000N 0110000E', row])
        got[row] = (r['complete'], r['points'])
    c.eq(got, {row: (False, []) for row in got}, 'seven rows: none complete, none retained — the good row before them is not kept either', what='refused')


@case('K1099', 'Coordinate tables (6): two pairs of coordinates on one row are not guessed — the table is refused',
      'K', static=True, tags=('procedure-readers',),
      rule='the user\'s branch v3-eaip-resume (3887e92c8): `test_two_pairs_are_not_guessed`, invented rows')
def k1099(c):
    R, P, S, V = _tools()
    r = P.read(['Fix/Point Coordinates', 'AXOPA 420000N 0110000E 430000N 0120000E'])
    c.eq((r['complete'], r['points']), (False, []), 'refused', what='pairs')


@case('K1100', 'Coordinate tables (7): no heading, no table; the same identifier at two positions keeps both rows and says it',
      'K', static=True, tags=('procedure-readers',),
      rule='the user\'s branch v3-eaip-resume (3887e92c8): `test_header_and_conflicts`, invented rows')
def k1100(c):
    R, P, S, V = _tools()
    r = P.read(['Fix/Point Coordinates', 'AXOPA 420000N 0110000E', 'AXOPA 430000N 0120000E'])
    c.eq((P.read(['AXOPA 420000N 0110000E'])['complete'], r['complete'], len(r['points']), 'conflicting' in r['warnings'][0]), (False, False, 2, True), 'a row with no heading is not a table; a conflict keeps both rows and warns', what='conflict')


@case('K1101', 'Coordinate tables (8): the heading of coordinates, the line of columns (the datum WGS-84 when it is printed) and the end of the table — the amendment line stops the reading',
      'K', static=True, tags=('procedure-readers',),
      rule='the user\'s branch v3-eaip-resume (3887e92c8): `test_coordinate_header_and_stop`, invented rows')
def k1101(c):
    R, P, S, V = _tools()
    r = P.read(['Waypoint coordinates', 'Waypoint name WGS-84 latitude WGS-84 longitude', 'AXOPA 420000N 0110000E', 'AIRAC AIP AMDT 01/26', 'not in table'])
    c.eq((r['complete'], len(r['points']), r['points'][0]['datum']), (True, 1, 'WGS84'), 'one point, the datum printed, the rest not read', what='stop')


@case('K1102', 'Coordinate tables (9): the bounds and the empty tables — nothing, a list of nothing, ten thousand rows and one, a row of a million characters, a heading with no row: never complete',
      'K', static=True, tags=('procedure-readers',),
      rule='the user\'s branch v3-eaip-resume (3887e92c8): `test_bounds_and_empty_tables`, invented rows')
def k1102(c):
    R, P, S, V = _tools()
    got = [P.read(rows)['complete'] for rows in [None, [None], ['x'] * 10001, ['x' * 1000001], ['Fix/Point Coordinates']]]
    c.eq(got, [False] * 5, 'none is complete', what='bounds')


@case('K1103', 'VFR labels (1): every standalone VRP marker and its multi-line uppercase name — what comes before the first marker is not read, and the markers and labels are counted',
      'K', static=True, tags=('vfr-readers',),
      rule='the user\'s branch v3-eaip-resume (6c7d8c34e): `test_all_markers_and_multiline_names`, invented names')
def k1103(c):
    R, P, S, V = _tools()
    r = V.read(['TOWNS BEFORE MARKERS\nVRP\nNORTH LAKE\nVRP\nSOUTH\nROUNDABOUT\n123'])
    c.eq(([p['label'] for p in r['points']], r['counts']), (['NORTH LAKE', 'SOUTH ROUNDABOUT'], {'markers': 2, 'labels': 2, 'unreadMarkers': 0}), 'two names, the second on two lines; two markers, two labels', what='labels')


@case('K1104', 'VFR labels (2): the road names and the end of the page — a name with a slash and a number is read, a last marker with no more rows is read',
      'K', static=True, tags=('vfr-readers',),
      rule='the user\'s branch v3-eaip-resume (6c7d8c34e): `test_road_names_and_eof`, invented names')
def k1104(c):
    R, P, S, V = _tools()
    c.eq(V.read(['VRP\nM12/M13\nINTERCHANGE'])['points'][0]['label'], 'M12/M13 INTERCHANGE', 'the road name is a label', what='road')


@case('K1105', 'VFR labels (3): a change note and a sentence that mentions a VRP never make a point',
      'K', static=True, tags=('vfr-readers',),
      rule='the user\'s branch v3-eaip-resume (6c7d8c34e): `test_changes_and_prose_never_create_a_point`, invented names')
def k1105(c):
    R, P, S, V = _tools()
    r = V.read(['CHANGE VRP ADDED\nNORTH LAKE\nFollow the VRP to the south'])
    c.eq((r['points'], r['counts']['markers']), ([], 0), 'no point, no marker counted', what='prose')


@case('K1106', 'VFR labels (4): a marker with no readable name is COUNTED as unread, with its warning — a number, a name in mixed case',
      'K', static=True, tags=('vfr-readers',),
      rule='the user\'s branch v3-eaip-resume (6c7d8c34e): `test_unread_marker_is_counted`, invented names')
def k1106(c):
    R, P, S, V = _tools()
    r = V.read(['VRP\n123\nVRP\nNorth mixed case'])
    c.eq((r['counts'], len(r['warnings'])), ({'markers': 2, 'labels': 0, 'unreadMarkers': 2}, 2), 'two markers, no label, two warnings', what='unread')


@case('K1107', 'VFR labels (5): no geometry, no DCT, no default level — the position is empty, the routes are empty, the reading is NOT complete, and nothing else is claimed',
      'K', static=True, tags=('vfr-readers',),
      rule='the user\'s branch v3-eaip-resume (6c7d8c34e): `test_no_geometry_dct_or_default_levels`, invented names')
def k1107(c):
    R, P, S, V = _tools()
    r = V.read(['VRP\nNORTH LAKE\n123'])
    c.eq((r['complete'], r['routes'], r['points'][0]['position'], 'alt' in r['points'][0]), (False, [], None, False), 'a label only', what='no geometry')


@case('K1108', 'VFR labels (6): an oversized name is not truncated — a name of eighty-one characters, a name on six rows: no point',
      'K', static=True, tags=('vfr-readers',),
      rule='the user\'s branch v3-eaip-resume (6c7d8c34e): `test_oversize_name_is_not_truncated`, invented names')
def k1108(c):
    R, P, S, V = _tools()
    c.eq((V.read(['VRP\n' + 'X' * 81])['points'], V.read(['VRP\n' + 'AXOPA\n' * 6])['points']), ([], []), 'refused, not cut', what='oversize')


@case('K1109', 'VFR labels (7): accented published names are not lost — an accent, a ring, a diaeresis',
      'K', static=True, tags=('vfr-readers',),
      rule='the user\'s branch v3-eaip-resume (6c7d8c34e): `test_accented_published_names_are_not_lost`, invented names')
def k1109(c):
    R, P, S, V = _tools()
    r = V.read(['VRP\nÉTANG NORD\n123\nVRP\nLÅNGSJÖN'])
    c.eq([p['label'] for p in r['points']], ['ÉTANG NORD', 'LÅNGSJÖN'], 'both names whole', what='accents')


@case('K1110', 'VFR labels (8): the page of a label is kept, and the bounds — no page, no list, a list of sixty-five pages, a page of two million characters: never complete',
      'K', static=True, tags=('vfr-readers',),
      rule='the user\'s branch v3-eaip-resume (6c7d8c34e): `test_page_and_bounds`, invented names')
def k1110(c):
    R, P, S, V = _tools()
    got = [V.read(p)['complete'] for p in [None, [], [None], ['x'] * 65, ['x' * 2000001]]]
    c.eq((V.read(['No marker', 'VRP\nWEST LAKE'])['points'][0]['page'], got), (2, [False] * 5), 'the label of the second page says page 2; every bound refuses', what='bounds')
