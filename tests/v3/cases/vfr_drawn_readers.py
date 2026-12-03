"""Area K - two PURE readers of what a VFR chart DRAWS, on INVENTED paths and glyphs (`tools/vfr_circuit_vectors.py`, `tools/vfr_glyph_holds.py`; the user's branch v3-eaip-resume, 2 December 2026).

The first reads the traces of a recommended-circuit diagram (the cubic curves, the separate moves, the open ends of the source commands); the second reads the rings and the arrows of the visual holding patterns, matched by the printed legend. They take what a bounded PDF child gives (the page's vector paths, or the outlines of the embedded glyphs with their native boxes) and return source geometry in PDF points: no geographic position, no direction of flight, no runway assignment, no altitude, no centerline is inferred, and the result says it is not complete. None is called by the launcher or by a page yet: they are dead code until a coordinator calls them (a lot of its own); the cases are the contract of the readers.

Rules covered
  * K1112–K1122 the circuit traces: the exact native commands, the curve with its error bound in PDF points, a move and an open end never bridged, a closure only when explicit, roads / frames / dashes / other paints not relabelled, a wrong or double template refused, invalid geometry not partially kept, clipping not guessed, the bounds, the crossings not merged, and the real bounded child on an invented PDF (K1122, skipped without the optional PDFium).
  * K1123–K1133 the holding glyphs: the ring, the arrows and the limits said (K1123), no font name or character (K1124), the independent native box must agree (K1125), no invented direction (K1126), a wrong ring shape (K1127), no legend or viewport guess (K1128), unqualified embedding and flags (K1129), bounds (K1130), a reflection changes the sense (K1131), font units and a singular matrix (K1132), a duplicate identity (K1133).
"""
import copy
import math
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

from lib import ROOT, case


def _tools():
    tools = str(ROOT / 'tools')
    if tools not in sys.path:
        sys.path.insert(0, tools)
    import vfr_circuit_vectors as C
    import vfr_glyph_holds as G
    return C, G


def circuit():
    return {'schema': 1, 'sizePt': [600, 800],
            'labels': [{'text': 'VISUAL CIRCUIT RWY 09/27 - RECOMMENDED TURNS TO BASE LEG'}],
            'paths': [{'object': 17, 'stroke': True, 'fillRule': 0, 'stroke_rgba': [40, 45, 150, 255],
                       'fill_rgba': [0, 0, 0, 255], 'widthPt': 2., 'dashPt': [],
                       'commands': [['m', [100, 100]], ['c', [100, 500], [500, 500], [500, 100]]]}]}


def polygon(points):
    return [['m', points[0]]] + [['l', p] for p in points[1:]] + [['h']]


# two invented octagons form a ring (the hole has the other winding), and a triangle is an arrow
OUTER = [[0, .1], [.1, 0], [.9, 0], [1, .1], [1, .4], [.9, .5], [.1, .5], [0, .4]]
INNER = [[.02, .105], [.02, .395], [.105, .48], [.895, .48], [.98, .395], [.98, .105], [.895, .02], [.105, .02]]
RING = polygon(OUTER) + polygon(INNER)
TRI = polygon([[0, 0], [.6, 0], [.3, .55]])


def glyph(index, commands, matrix, origin, token):
    points = [p for c in commands for p in c[1:]]
    xs, ys = [p[0] for p in points], [p[1] for p in points]
    placed = [[origin[0] + matrix[0] * x + matrix[2] * y, origin[1] + matrix[1] * x + matrix[3] * y] for x in (min(xs), max(xs)) for y in (min(ys), max(ys))]
    bbox = [min(p[0] for p in placed), min(p[1] for p in placed), max(p[0] for p in placed), max(p[1] for p in placed)]
    return dict(index=index, commands=copy.deepcopy(commands), fontToken=token, fillRgba=[20, 20, 20, 255], embedded=1,
                unicodeError=0, generated=0, renderMode=0, fontSize=1, matrix=[*matrix, *origin], origin=origin, bbox=bbox)


def holds():
    gs = [glyph(1, RING, [100, 0, 0, 100], [50, 50], 'a'),
          glyph(2, TRI, [0, 20, -20, 0], [100, 44], 'b'), glyph(3, TRI, [0, -20, 20, 0], [100, 106], 'b'),
          glyph(4, RING, [50, 0, 0, 50], [300, 400], 'a'),
          glyph(5, TRI, [0, 10, -10, 0], [325, 397], 'b'), glyph(6, TRI, [0, -10, 10, 0], [325, 428], 'b')]
    return dict(schema=1, sizePt=[600, 800], glyphs=gs, labels=[dict(text='Visual Holding Pattern', bbox=[40, 30, 160, 40])],
                viewports=[{'/BBox': [0, 800, 600, 200], '/Measure': {'/Subtype': '/GEO'}}])


@case('K1112', 'VFR circuit curves (1): the exact native commands are preserved and the semantics stay unknown — runways only mentioned, direction unknown, no geographic geometry, no altitude, the result not complete, and the input is not shared with the output',
      'K', static=True, tags=('vfr-readers',),
      rule='the user\'s branch v3-eaip-resume (f5529c9ca): `test_exact_native_commands_and_unknown_semantics`, invented diagram')
def k1112(c):
    C, G = _tools()
    n = circuit()
    r = C.read(n)
    t = r['traces'][0]
    c.eq((len(r['traces']), r['warnings'], t['commandsPdf'] == n['paths'][0]['commands'], r['runwaysMentioned'], t['runwayAssignment'], t['direction'], t['geographicGeometry'], t['altitudes'], r['complete'], 'clipping-and-occlusion' in r['unread']),
         (1, [], True, ['09', '27'], None, 'unknown', None, None, False, True), 'one trace with its commands; the runways are chart metadata; nothing operational or geographic is read; not complete', what='trace')
    n['paths'][0]['commands'][0][1][0] = 200
    c.eq(t['commandsPdf'][0][1][0], 100, 'the result is a copy: a change of the input does not change it', what='copy')


@case('K1113', 'VFR circuit curves (2): a known curve and an explicit error bound — the polyline starts and ends where the curve does, and stays within 0.25 PDF point of it (a statement in PDF points, not in geography)',
      'K', static=True, tags=('vfr-readers',),
      rule='the user\'s branch v3-eaip-resume (f5529c9ca): `test_known_curve_and_explicit_pdf_error_bound`, invented curve')
def k1113(c):
    C, G = _tools()
    t = C.read(circuit())['traces'][0]
    s = t['segmentsPdf'][0]

    def distance(p, a, b):
        ux, uy = b[0] - a[0], b[1] - a[1]
        vx, vy = p[0] - a[0], p[1] - a[1]
        length = math.hypot(ux, uy)
        if length and 0 <= ux * vx + uy * vy <= length * length:
            return abs(ux * vy - uy * vx) / length
        return min(math.dist(p, a), math.dist(p, b))
    errors = []
    for k in range(1001):
        q = k / 1000
        p = [100 + 1200 * q * q - 800 * q * q * q, 100 + 1200 * q - 1200 * q * q]
        errors.append(min(distance(p, a, b) for a, b in zip(s, s[1:])))
    c.eq((s[0], s[-1], s[0] != s[-1], max(errors) <= .25, t['sampleErrorPt']), ([100, 100], [500, 100], True, True, .25), 'the ends of the curve, open, and the largest gap to the true curve is within the stated bound', what='curve')


@case('K1114', 'VFR circuit curves (3): a move and an open end never get a bridge — a second move makes a second segment that does not join the first',
      'K', static=True, tags=('vfr-readers',),
      rule='the user\'s branch v3-eaip-resume (f5529c9ca): `test_moves_and_open_ends_never_get_a_bridge`, invented diagram')
def k1114(c):
    C, G = _tools()
    n = circuit()
    n['paths'][0]['commands'] += [['m', [150, 250]], ['l', [200, 300]]]
    segments = C.read(n)['traces'][0]['segmentsPdf']
    c.eq((len(segments), segments[1], segments[0][-1] != segments[1][0]), (2, [[150, 250], [200, 300]], True), 'two segments, not joined', what='moves')


@case('K1115', 'VFR circuit curves (4): a closure only when the source closes — an explicit « h » returns to the start',
      'K', static=True, tags=('vfr-readers',),
      rule='the user\'s branch v3-eaip-resume (f5529c9ca): `test_explicit_close_only`, invented diagram')
def k1115(c):
    C, G = _tools()
    n = circuit()
    n['paths'][0]['commands'].append(['h'])
    s = C.read(n)['traces'][0]['segmentsPdf'][0]
    c.eq(s[0], s[-1], 'the closed path ends at its start', what='close')


@case('K1116', 'VFR circuit curves (5): roads, frames and dashes are not relabelled — another colour, another width, a dash pattern, another fill rule, a rectangle frame: no trace',
      'K', static=True, tags=('vfr-readers',),
      rule='the user\'s branch v3-eaip-resume (f5529c9ca): `test_roads_frames_and_dashes_are_not_relabelled`, invented diagram')
def k1116(c):
    C, G = _tools()
    got = []
    for change in [{'stroke_rgba': [0, 175, 240, 255]}, {'widthPt': 1.4}, {'dashPt': [3., 2.]}, {'fillRule': 2},
                   {'commands': [['m', [50, 50]], ['l', [550, 50]], ['l', [550, 750]], ['l', [50, 750]], ['h']]}]:
        n = circuit()
        n['paths'][0].update(change)
        got.append(C.read(n)['traces'])
    c.eq(got, [[]] * 5, 'none of the five is a circuit trace', what='not relabelled')


@case('K1117', 'VFR circuit curves (6): a wrong or double template is refused — no heading, another chart heading, the same heading twice',
      'K', static=True, tags=('vfr-readers',),
      rule='the user\'s branch v3-eaip-resume (f5529c9ca): `test_wrong_or_ambiguous_template_is_refused`, invented diagram')
def k1117(c):
    C, G = _tools()
    got = []
    for labels in [[], [{'text': 'VISUAL APPROACH CHART - ICAO'}], circuit()['labels'] * 2]:
        n = circuit()
        n['labels'] = labels
        got.append(C.read(n)['traces'])
    c.eq(got, [[]] * 3, 'no trace', what='template')


@case('K1118', 'VFR circuit curves (7): invalid native geometry is not partially kept — an unknown command, a curve with two points, a number that is not finite, a boolean as a coordinate, a path with no move',
      'K', static=True, tags=('vfr-readers',),
      rule='the user\'s branch v3-eaip-resume (f5529c9ca): `test_invalid_native_geometry_is_not_partially_kept`, invented diagram')
def k1118(c):
    C, G = _tools()
    got = []
    for command in [['x'], ['c', [0, 0], [1, 1]], ['l', [float('nan'), 1]], ['m', [True, 1]]]:
        n = circuit()
        n['paths'][0]['commands'].append(command)
        got.append(C.read(n)['traces'])
    n = circuit()
    n['paths'][0]['commands'][0] = ['l', [100, 100]]
    got.append(C.read(n)['traces'])
    c.eq(got, [[]] * 5, 'the whole diagram is refused each time', what='invalid')


@case('K1119', 'VFR circuit curves (8): clipping is not guessed — a trace that leaves the page is refused',
      'K', static=True, tags=('vfr-readers',),
      rule='the user\'s branch v3-eaip-resume (f5529c9ca): `test_clipping_is_not_guessed`, invented diagram')
def k1119(c):
    C, G = _tools()
    n = circuit()
    n['paths'][0]['commands'][1][1] = [100, 900]
    c.eq(C.read(n)['traces'], [], 'refused', what='clipping')


@case('K1120', 'VFR circuit curves (9): the inputs and the sample limits — nothing, an empty dictionary, a boolean as the schema, an infinite page size, five thousand and one paths: no trace',
      'K', static=True, tags=('vfr-readers',),
      rule='the user\'s branch v3-eaip-resume (f5529c9ca): `test_inputs_and_sample_limits`, invented diagram')
def k1120(c):
    C, G = _tools()
    got = [C.read(n)['traces'] for n in [None, {}, {'schema': True}, {'schema': 1, 'sizePt': [float('inf'), 800]}]]
    n = circuit()
    n['paths'] *= 5001
    got.append(C.read(n)['traces'])
    c.eq(got, [[]] * 5, 'no trace', what='bounds')


@case('K1121', 'VFR circuit curves (10): crossings and equal endpoints do not merge two objects — two identical paths give two traces, each with its source identity',
      'K', static=True, tags=('vfr-readers',),
      rule='the user\'s branch v3-eaip-resume (f5529c9ca): `test_crossings_and_equal_endpoints_do_not_merge_objects`, invented diagram')
def k1121(c):
    C, G = _tools()
    n = circuit()
    p = copy.deepcopy(n['paths'][0])
    p['object'] = 23
    n['paths'].append(p)
    r = C.read(n)
    c.eq((len(r['traces']), [t['sourceObject'] for t in r['traces']]), (2, [17, 23]), 'two traces, 17 and 23', what='merge')


@case('K1122', 'VFR circuit curves (11): an invented PDF through the REAL bounded child (`pdf_vfr_vectors_child.py` under `pdf_guard`) — the blue curve is read with its exact commands, the road of another colour is not; skipped without the optional PDFium',
      'K', static=True, tags=('vfr-readers',),
      rule='the user\'s branch v3-eaip-resume (f5529c9ca): `test_invented_pdf_through_the_real_bounded_child`, invented PDF')
def k1122(c):
    import importlib.util
    import json
    C, G = _tools()
    if not importlib.util.find_spec('pypdfium2'):
        return c.skip('the optional native PDFium is absent')
    import pdf_guard
    from aip_capture import staged_pdf
    stream = (b'BT /F1 10 Tf 30 760 Td (VISUAL CIRCUIT RWY 09/27 - RECOMMENDED TURNS TO BASE LEG) Tj ET\n'
              b'0.2 0.2 0.6 RG 2 w 100 100 m 100 500 500 500 500 100 c S\n'
              b'0 0.7 0.95 RG 1.5 w 50 50 m 550 50 l S\n')
    objects = [b'<< /Type /Catalog /Pages 2 0 R >>', b'<< /Type /Pages /Kids [3 0 R] /Count 1 >>',
               b'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 600 800] /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>',
               b'<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>',
               b'<< /Length ' + str(len(stream)).encode() + b' >>\nstream\n' + stream + b'endstream']
    pdf, offsets = b'%PDF-1.4\n', []
    for number, obj in enumerate(objects, 1):
        offsets.append(len(pdf))
        pdf += str(number).encode() + b' 0 obj\n' + obj + b'\nendobj\n'
    start = len(pdf)
    pdf += b'xref\n0 6\n0000000000 65535 f \n'
    pdf += b''.join(f'{o:010d} 00000 n \n'.encode() for o in offsets)
    pdf += b'trailer\n<< /Size 6 /Root 1 0 R >>\nstartxref\n' + str(start).encode() + b'\n%%EOF'
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        with staged_pdf(pdf, Path(folder)) as (data, path):
            try:
                got = pdf_guard.read_text(data, path, count=1, child=ROOT / 'tools' / 'pdf_vfr_vectors_child.py')
            except pdf_guard.PdfError as e:
                return c.skip(f'the guarded child did not run here ({e.reason})')
    parsed = C.read(json.loads(got['texts'][0]))
    c.eq((len(parsed['traces']), parsed['warnings'], parsed['traces'][0]['commandsPdf'][0], parsed['traces'][0]['commandsPdf'][1]),
         (1, [], ['m', [100., 100.]], ['c', [100., 500.], [500., 500.], [500., 100.]]), 'the blue curve only, its commands exact', what='child')


@case('K1123', 'VFR holding glyphs (1): the ring and its two arrows are read from the legend — a clockwise hold, two contours (the ring and its hole), no geographic geometry, no flight centerline, not complete, no world transform, the input unchanged',
      'K', static=True, tags=('vfr-readers',),
      rule='the user\'s branch v3-eaip-resume (f5529c9ca): `test_ring_arrows_and_explicit_limits`, invented glyphs')
def k1123(c):
    C, G = _tools()
    n = holds()
    before = copy.deepcopy(n)
    r = G.read(n)
    h = r['holds'][0]
    c.eq((r['warnings'], len(r['holds']), h['diagramDirection'], len(h['arrows']), len(h['contoursPdf']), h['geographicGeometry'], h['flightCenterline'], r['complete'], r['georeferencingApplied'], n == before),
         ([], 1, 'clockwise', 2, 2, None, None, False, False, True), 'one hold, its sense from two arrows, its two contours; nothing geographic; the input untouched', what='hold')


@case('K1124', 'VFR holding glyphs (2): the template uses no font name, no character and no unicode value — only the legend\'s outlines',
      'K', static=True, tags=('vfr-readers',),
      rule='the user\'s branch v3-eaip-resume (f5529c9ca): `test_template_uses_no_font_name_or_character`, invented glyphs')
def k1124(c):
    C, G = _tools()
    n = holds()
    for g in n['glyphs']:
        g['fontToken'] = 'opaque-' + g['fontToken']
        g['text'] = 'arbitrary'
        g['unicode'] = 999
    c.eq(len(G.read(n)['holds']), 1, 'the hold is still read', what='template')


@case('K1125', 'VFR holding glyphs (3): the independent native character box must agree with the placement by the matrix — 0.3 point of disagreement refuses the hold',
      'K', static=True, tags=('vfr-readers',),
      rule='the user\'s branch v3-eaip-resume (f5529c9ca): `test_independent_native_box_must_agree`, invented glyphs')
def k1125(c):
    C, G = _tools()
    n = holds()
    n['glyphs'][3]['bbox'][0] += .3
    c.eq(G.read(n)['holds'], [], 'no hold', what='box')


@case('K1126', 'VFR holding glyphs (4): missing arrows do not invent a direction — the ring is read, the sense stays unknown',
      'K', static=True, tags=('vfr-readers',),
      rule='the user\'s branch v3-eaip-resume (f5529c9ca): `test_missing_arrows_does_not_invent_direction`, invented glyphs')
def k1126(c):
    C, G = _tools()
    n = holds()
    n['glyphs'] = n['glyphs'][:4]
    r = G.read(n)
    c.eq((len(r['holds']), r['holds'][0]['diagramDirection']), (1, 'unknown'), 'the ring, no sense', what='arrows')


@case('K1127', 'VFR holding glyphs (5): a wrong ring shape is not matched — a point moved by 0.01, and two contours of the same winding (a disk, not a ring)',
      'K', static=True, tags=('vfr-readers',),
      rule='the user\'s branch v3-eaip-resume (f5529c9ca): `test_wrong_ring_shape_is_not_matched`, invented glyphs')
def k1127(c):
    C, G = _tools()
    n = holds()
    n['glyphs'][3]['commands'][1][1][0] += .01
    first = G.read(n)['holds']
    n = holds()
    for j in (0, 3):
        n['glyphs'][j]['commands'] = polygon(OUTER) + polygon(INNER[::-1])
    c.eq((first, G.read(n)['holds']), ([], []), 'no hold in either case', what='shape')


@case('K1128', 'VFR holding glyphs (6): no georeference or legend is guessed — without the labels, or without the viewports, nothing is read',
      'K', static=True, tags=('vfr-readers',),
      rule='the user\'s branch v3-eaip-resume (f5529c9ca): `test_no_georeference_or_legend_guess`, invented glyphs')
def k1128(c):
    C, G = _tools()
    got = []
    for key in ('labels', 'viewports'):
        n = holds()
        n[key] = []
        got.append(G.read(n)['holds'])
    c.eq(got, [[], []], 'no hold', what='legend')


@case('K1129', 'VFR holding glyphs (7): an unqualified embedding or flags refuse the hold — not embedded, generated, another render mode, a unicode map error',
      'K', static=True, tags=('vfr-readers',),
      rule='the user\'s branch v3-eaip-resume (f5529c9ca): `test_unqualified_embedding_and_flags`, invented glyphs')
def k1129(c):
    C, G = _tools()
    got = []
    for key, value in [('embedded', 0), ('generated', True), ('renderMode', 1), ('unicodeError', 1)]:
        n = holds()
        n['glyphs'][0][key] = value
        got.append(G.read(n)['holds'])
    c.eq(got, [[]] * 4, 'no hold in any of the four', what='flags')


@case('K1130', 'VFR holding glyphs (8): invalid input is bounded and refused — nothing, an empty dictionary, a boolean schema, 501 glyphs, a viewport that is not a dictionary, a number that is not finite in an outline',
      'K', static=True, tags=('vfr-readers',),
      rule='the user\'s branch v3-eaip-resume (f5529c9ca): `test_invalid_input_is_bounded_and_refused`, invented glyphs')
def k1130(c):
    C, G = _tools()
    got = [G.read(n)['holds'] for n in (None, {}, dict(schema=True), dict(schema=1, glyphs=[{}] * 501, sizePt=[600, 800]))]
    n = holds()
    n['viewports'] = [{'/Measure': []}]
    got.append(G.read(n)['holds'])
    n = holds()
    n['glyphs'][0]['commands'][0][1][0] = float('nan')
    got.append(G.read(n)['holds'])
    c.eq(got, [[]] * 6, 'no hold in any of the six', what='bounds')


@case('K1131', 'VFR holding glyphs (9): a reflection changes the sense without joining or refitting — the mirrored ring and arrows read counterclockwise',
      'K', static=True, tags=('vfr-readers',),
      rule='the user\'s branch v3-eaip-resume (f5529c9ca): `test_reflection_changes_sense_without_joining_or_refitting`, invented glyphs')
def k1131(c):
    C, G = _tools()
    n = holds()
    for j in (3, 4, 5):
        g = n['glyphs'][j]
        m = g['matrix']
        origin = [600 - g['origin'][0], g['origin'][1]]
        n['glyphs'][j] = glyph(g['index'], g['commands'], [-m[0], m[1], -m[2], m[3]], origin, g['fontToken'])
    r = G.read(n)
    c.eq((r['warnings'], r['holds'][0]['diagramDirection']), ([], 'counterclockwise'), 'the sense is reversed', what='reflection')


@case('K1132', 'VFR holding glyphs (10): font units and a singular matrix are not guessed — a font size of 2 and a null matrix refuse the hold',
      'K', static=True, tags=('vfr-readers',),
      rule='the user\'s branch v3-eaip-resume (f5529c9ca): `test_font_units_and_singular_matrix_are_not_guessed`, invented glyphs')
def k1132(c):
    C, G = _tools()
    got = []
    for key, value in [('fontSize', 2), ('matrix', [0, 0, 0, 0, 0, 0])]:
        n = holds()
        n['glyphs'][3][key] = value
        got.append(G.read(n)['holds'])
    c.eq(got, [[], []], 'no hold', what='units')


@case('K1133', 'VFR holding glyphs (11): a duplicate identity is refused — two glyphs with the same index',
      'K', static=True, tags=('vfr-readers',),
      rule='the user\'s branch v3-eaip-resume (f5529c9ca): `test_duplicate_identity_is_refused`, invented glyphs')
def k1133(c):
    C, G = _tools()
    n = holds()
    n['glyphs'][-1]['index'] = 1
    c.eq(G.read(n)['holds'], [], 'no hold', what='identity')


@case('K1323', 'VFR curve sampling: the bound of vertices of a path bounds the WORK of a call, not only its answer — on invented subpaths whose vertices together exceed it, the sampling stops in the subpath that crosses the bound, for straight '
      'and for curved subpaths; exactly at the bound the answer is complete', 'K', static=True, tags=('vfr-readers',),
      rule='Security, through the relay, 3 Dec 2026: the bound of 20,000 vertices limited the output and not the work; before any first caller of the source-vector traces, a cumulative counter in `_segments`')
def k1323(c):
    C, G = _tools()
    drawn = []

    def subpaths(count, step):
        for k in range(count):
            drawn.append(k)
            yield ['m', [0, 0]]
            yield step

    def read(count, step):
        drawn.clear()
        try:
            return sum(map(len, C._segments(subpaths(count, step), .25))), len(drawn)
        except ValueError as e:
            return str(e).endswith('sample bound'), len(drawn)

    line, curve = ['l', [1, 0]], ['c', [0, 300], [300, 300], [300, 0]]
    with patch.object(C, 'MAX_SAMPLES', 200):
        one = len(C._segments([['m', [0, 0]], curve], .25)[0])
        c.ok(2 < one <= 200, str(one), 'one invented curve alone is under the bound (the case is not vacuous)')
        c.eq(read(100, line), (200, 100), 'a hundred straight subpaths of two vertices: exactly the bound, all answered', what='at the bound')
        c.eq(read(5000, line), (True, 101), 'five thousand: refused in the 101st subpath, the others never drawn', what='lines')
        c.eq(read(200 // one, curve), (200 // one * one, 200 // one), 'the curves that fit are all answered', what='curves that fit')
        c.eq(read(5000, curve), (True, 200 // one + 1), 'five thousand curves: refused in the first one that crosses the bound', what='curves')
