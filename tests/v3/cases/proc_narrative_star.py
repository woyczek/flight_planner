"""Area K - a PURE reader of an OCR'd narrative STAR and its prefix-DMS coordinate appendix, on INVENTED positioned words (`tools/proc_narrative_star.py`; the user's branch v3-eaip-resume, 2 December 2026).

The reader takes the positioned words of up to four pages (the OCR gives each word with its box, a confidence and, from the bounded child, an independent second reading) and returns the points and the procedure that the page PRINTS: the STAR name and the From / To narrative with their minimum altitudes and the speed cap at the destination, the waypoint appendix with hemisphere-prefix coordinates, and — only beneath their own explicit headings — the transition altitude and the RNAV / GNSS statement. Nothing is trusted: every result keeps `status: ocr-unverified`, `verificationRequired` and `complete: false`; both readings of a number are kept and a conflict refuses the affected procedure or table; a letter O is never read as a zero; the datum and the unit are known only if printed on a page of the same chart. None is called by the launcher or by a page yet.

Rules covered
  * K1161 the fields and the unverified status; K1162 the independent reading is not a substitution of characters; K1163 and K1164 conflicting numeric or coordinate readings refuse; K1165 letters are never changed to digits; K1166 mixed identities or dates; K1167 no default datum or unit; K1168 duplicate headers or a shifted cell; K1169 extra or unknown prose is never discarded; K1170 the identity is the printed one, never a filename.
  * K1171 the bounds; K1172 translation and scale; K1173 a low confidence is unread; K1174 a duplicate point and invalid DMS; K1175 southern and western hemispheres; K1176 the explicit transition and PBN contexts; K1177 a conflicting context stays unread; K1178 an unscoped statement is no permission.
  * K1179 and K1180 (in the commit of the OCR child): the real child on an invented PDF, and the refusal of an oversized page.
  * K1332 the cause of the refusal of a page too large for the optical reading (the real child with fake libraries).
"""
import copy
import sys

from lib import ROOT, case


def _tools():
    tools = str(ROOT / 'tools')
    if tools not in sys.path:
        sys.path.insert(0, tools)
    import proc_narrative_star as R
    return R


def word(text, x, y, width=None):
    return dict(text=text, x0=x, x1=x + (width or len(text) * 4), top=y, bottom=y + 8, confidence=.95)


def pages():
    def p(n, ws):
        return dict(schema=1, page=n, sizePt=[600, 800], status='ocr-unverified', words=[word(f'AD 2-ZZZZ-STAR-08L26R - {n}', 20, 20), word('09 JAN 2030', 20, 35), *ws])
    return [p(1, [word('WGS84 datum', 30, 600), word('ALTITUDES (ELEVATION AND HEIGHT) ARE IN FEET', 30, 620)]),
            p(2, [word('STAR NAME', 200, 100), word('PROCEDURE', 350, 100), word('AXOP1A', 210, 140),
                  word('From AXOPA at or above 5000.', 330, 135), word('To AXOPB at or above 4000,', 330, 155), word('maximum speed 190 KIAS.', 330, 175),
                  word('WAYPOINT COORDINATES', 300, 200), word('WP ID', 255, 220), word('Latitude', 330, 220), word('Longitude', 425, 220),
                  word('AXOPA', 250, 240), word('N51 00 00.0', 320, 240), word('E003 00 00.0', 420, 240),
                  word('AXOPB', 250, 260), word('N510100.0', 320, 260), word('E0030000.0', 420, 260), word('AIRAC AMDT 01/2030', 20, 750)])]


def find(p, text):
    return next(w for w in p[1]['words'] if w['text'] == text)


@case('K1161', 'OCR narrative STAR (1): the source fields are read and the result stays UNVERIFIED — the chart identity, the two points with their printed precision and datum, the procedure with its minimum altitudes and the speed cap at the destination, no path terminator, never complete; the input is not modified',
      'K', static=True, tags=('procedure-readers',),
      rule='the user\'s branch v3-eaip-resume (764a7a730): `test_source_fields_and_unverified_status`, invented words')
def k1161(c):
    R = _tools()
    p = pages()
    before = copy.deepcopy(p)
    r = R.read(p)
    proc = r['procedures'][0]
    c.eq((r['warnings'], (r['icao'], r['runways'], r['printedDate']), len(r['points']), r['points'][0]['precisionSec'], r['points'][0]['datum'], round(r['points'][1]['lat'] - (51 + 1 / 60), 9)),
         ([], ('ZZZZ', ['08L', '26R'], '2030-01-09'), 2, [.1, .1], 'WGS84', 0.0), 'the identity, the two points, the precision and the printed datum', what='points')
    c.eq(((proc['name'], proc['from'], proc['to']), proc['fromAltitude'], proc['maximumSpeed'], proc['pathTerminator'], r['complete'], r['verificationRequired'], proc['status'], p == before),
         (('AXOP1A', 'AXOPA', 'AXOPB'), dict(op='>=', value=5000, unit='FT'), dict(op='<=', value=190, unit='KIAS', at='AXOPB'), None, False, True, 'ocr-unverified', True),
         'the narrative, the speed cap attached to the destination, no path terminator, unverified, the input untouched', what='procedure')


@case('K1162', 'OCR narrative STAR (2): the independent reading is NOT a substitution of characters — a number that the first reading spells with letter o is read only when the second reading agrees, and without it the procedure is refused; both readings stay in the evidence',
      'K', static=True, tags=('procedure-readers',),
      rule='the user\'s branch v3-eaip-resume (764a7a730): `test_independent_reading_is_not_a_character_substitution`, invented words')
def k1162(c):
    R = _tools()
    p = pages()
    w = find(p, 'From AXOPA at or above 5000.')
    w['text'] = 'FromAXOPAatorabove5ooo.'
    w['alternatives'] = [dict(text='From AXOPA at or above 5000.', confidence=.91)]
    r = R.read(p)
    got = (r['procedures'][0]['fromAltitude']['value'], '5ooo' in r['procedures'][0]['sourceWords'][0]['text'])
    w['alternatives'] = []
    c.eq((got, R.read(p)['procedures']), ((5000, True), []), 'read with the agreeing second reading (the first kept in the evidence); refused without it', what='alternatives')


@case('K1163', 'OCR narrative STAR (3): conflicting numeric readings refuse the procedure — 5000 against 6000 — and the points are kept',
      'K', static=True, tags=('procedure-readers',),
      rule='the user\'s branch v3-eaip-resume (764a7a730): `test_conflicting_numeric_readings_refuse_procedure`, invented words')
def k1163(c):
    R = _tools()
    p = pages()
    find(p, 'From AXOPA at or above 5000.')['alternatives'] = [dict(text='From AXOPA at or above 6000.', confidence=.99)]
    r = R.read(p)
    c.eq((r['procedures'], len(r['points'])), ([], 2), 'no procedure, the two points kept', what='conflict')


@case('K1164', 'OCR narrative STAR (4): conflicting coordinate readings refuse the table',
      'K', static=True, tags=('procedure-readers',),
      rule='the user\'s branch v3-eaip-resume (764a7a730): `test_conflicting_coordinate_readings_refuse_table`, invented words')
def k1164(c):
    R = _tools()
    p = pages()
    find(p, 'N510100.0')['alternatives'] = [dict(text='N510200.0', confidence=.99)]
    c.eq(R.read(p)['points'], [], 'no point', what='coordinates')


@case('K1165', 'OCR narrative STAR (5): the letters of a coordinate are never changed to digits — « N51O1OO.O » is unread',
      'K', static=True, tags=('procedure-readers',),
      rule='the user\'s branch v3-eaip-resume (764a7a730): `test_coordinate_letters_are_never_changed_to_digits`, invented words')
def k1165(c):
    R = _tools()
    p = pages()
    find(p, 'N510100.0')['text'] = 'N51O1OO.O'
    c.eq(R.read(p)['points'], [], 'no point', what='O and 0')


@case('K1166', 'OCR narrative STAR (6): mixed identities or dates are refused — a page of another aerodrome, or of another printed date, in the same chart',
      'K', static=True, tags=('procedure-readers',),
      rule='the user\'s branch v3-eaip-resume (764a7a730): `test_mixed_identities_or_dates_are_refused`, invented words')
def k1166(c):
    R = _tools()
    got = []
    for a, b in [('ZZZZ', 'ZZZY'), ('09 JAN 2030', '10 JAN 2030')]:
        p = pages()
        for w in p[0]['words']:
            w['text'] = w['text'].replace(a, b)
        got.append(R.read(p)['points'])
    c.eq(got, [[], []], 'nothing is read', what='identity')


@case('K1167', 'OCR narrative STAR (7): no default datum and no default unit — without the printed pages, the datum and the altitude unit stay unknown and are said unread',
      'K', static=True, tags=('procedure-readers',),
      rule='the user\'s branch v3-eaip-resume (764a7a730): `test_no_default_datum_or_altitude_unit`, invented words')
def k1167(c):
    R = _tools()
    r = R.read([pages()[1]])
    c.eq((r['points'][0]['datum'], r['procedures'][0]['fromAltitude']['unit'], 'coordinate-datum' in r['unread'], 'altitude-unit' in r['unread']), (None, None, True, True), 'unknown and said so', what='datum')


@case('K1168', 'OCR narrative STAR (8): a duplicated heading or a shifted coordinate cell refuses the table',
      'K', static=True, tags=('procedure-readers',),
      rule='the user\'s branch v3-eaip-resume (764a7a730): `test_duplicate_headers_or_shifted_coordinate_cell_are_refused`, invented words')
def k1168(c):
    R = _tools()
    p = pages()
    p[1]['words'].append(copy.deepcopy(find(p, 'Latitude')))
    first = R.read(p)['points']
    p = pages()
    find(p, 'N510100.0')['top'] += 7
    find(p, 'N510100.0')['bottom'] += 7
    c.eq((first, R.read(p)['points']), ([], []), 'no point in either case', what='layout')


@case('K1169', 'OCR narrative STAR (9): extra or unknown prose is never discarded — one more sentence, or another waypoint than the table\'s: the procedure is refused',
      'K', static=True, tags=('procedure-readers',),
      rule='the user\'s branch v3-eaip-resume (764a7a730): `test_extra_or_unknown_prose_is_never_discarded`, invented words')
def k1169(c):
    R = _tools()
    p = pages()
    p[1]['words'].append(word('THEN TURN LEFT', 330, 185))
    first = R.read(p)['procedures']
    p = pages()
    find(p, 'To AXOPB at or above 4000,')['text'] = 'To AXOPC at or above 4000,'
    c.eq((first, R.read(p)['procedures']), ([], []), 'no procedure in either case', what='prose')


@case('K1170', 'OCR narrative STAR (10): the identity of the chart is the PRINTED one — a file name cannot replace it',
      'K', static=True, tags=('procedure-readers',),
      rule='the user\'s branch v3-eaip-resume (764a7a730): `test_printed_identity_cannot_be_replaced_by_a_filename`, invented words')
def k1170(c):
    R = _tools()
    p = pages()
    for q in p:
        q['words'] = q['words'][1:]
        q['filename'] = 'AD 2-ZZZZ-STAR-08L26R.pdf'
    c.eq(R.read(p)['points'], [], 'nothing is read', what='filename')


@case('K1171', 'OCR narrative STAR (11): invalid input and the bounds — nothing, an empty list, three times two pages, a boolean page number, a page size that is not finite, a status that is not unverified, a word of 401 characters: no point',
      'K', static=True, tags=('procedure-readers',),
      rule='the user\'s branch v3-eaip-resume (764a7a730): `test_invalid_input_and_bounds`, invented words')
def k1171(c):
    R = _tools()
    got = [R.read(p)['points'] for p in (None, [], pages() * 3)]
    for key, val in [('page', True), ('sizePt', [float('nan'), 800]), ('status', 'verified')]:
        p = pages()
        p[0][key] = val
        got.append(R.read(p)['points'])
    p = pages()
    p[1]['words'][0]['text'] = 'A' * 401
    got.append(R.read(p)['points'])
    c.eq(got, [[]] * 7, 'no point in any of the seven', what='bounds')


@case('K1172', 'OCR narrative STAR (12): a translation and a scale of the page do not change the data — the columns are measured from their headings',
      'K', static=True, tags=('procedure-readers',),
      rule='the user\'s branch v3-eaip-resume (764a7a730): `test_translation_and_scale_do_not_change_data`, invented words')
def k1172(c):
    R = _tools()
    p = pages()
    for q in p:
        q['sizePt'] = [v * 1.2 + 20 for v in q['sizePt']]
        for w in q['words']:
            for key in ('x0', 'x1', 'top', 'bottom'):
                w[key] = w[key] * 1.2 + 10
    r = R.read(p)
    c.eq((len(r['procedures']), r['points'][0]['lat']), (1, 51), 'the procedure and the latitude are the same', what='scale')


@case('K1173', 'OCR narrative STAR (13): a low confidence is unread — a point identifier read with a confidence of 0.1 refuses the table',
      'K', static=True, tags=('procedure-readers',),
      rule='the user\'s branch v3-eaip-resume (764a7a730): `test_low_confidence_is_unread`, invented words')
def k1173(c):
    R = _tools()
    p = pages()
    find(p, 'AXOPA')['confidence'] = .1
    c.eq(R.read(p)['points'], [], 'no point', what='confidence')


@case('K1174', 'OCR narrative STAR (14): a duplicated point and an invalid DMS are refused — the same identifier twice; minutes 60, seconds 60, latitude 91',
      'K', static=True, tags=('procedure-readers',),
      rule='the user\'s branch v3-eaip-resume (764a7a730): `test_duplicate_point_and_invalid_dms_are_refused`, invented words')
def k1174(c):
    R = _tools()
    p = pages()
    find(p, 'AXOPB')['text'] = 'AXOPA'
    got = [R.read(p)['points']]
    for value in ('N516000.0', 'N510060.0', 'N910000.0'):
        p = pages()
        find(p, 'N510100.0')['text'] = value
        got.append(R.read(p)['points'])
    c.eq(got, [[]] * 4, 'no point in any of the four', what='dms')


@case('K1175', 'OCR narrative STAR (15): the southern and western hemispheres — S and W give negative values',
      'K', static=True, tags=('procedure-readers',),
      rule='the user\'s branch v3-eaip-resume (764a7a730): `test_southern_and_western_hemispheres`, invented words')
def k1175(c):
    R = _tools()
    p = pages()
    for w in p[1]['words']:
        if w['text'].startswith('N51'):
            w['text'] = 'S' + w['text'][1:]
        if w['text'].startswith('E003'):
            w['text'] = 'W' + w['text'][1:]
    r = R.read(p)
    c.eq((r['points'][0]['lat'], r['points'][0]['lon']), (-51, -3), 'negative', what='hemispheres')


@case('K1176', 'OCR narrative STAR (16): the transition altitude and the RNAV / GNSS statement are read only beneath their explicit headings — a nearby label does not give them; the two « unread » entries go',
      'K', static=True, tags=('procedure-readers',),
      rule='the user\'s branch v3-eaip-resume (764a7a730): `test_explicit_transition_and_pbn_context`, invented words')
def k1176(c):
    R = _tools()
    p = pages()
    p[0]['words'] += [word('TRANSITION ALTITUDE', 230, 70, 80), word('18000', 270, 85), word('NEARBY INFO', 315, 78, 40), word('PBN INFO', 100, 110, 40), word('RNAV1 GNSS REQUIRED.', 65, 125, 110)]
    r = R.read(p)
    c.eq((r['transitionAltitude'], r['navigationRequirement'], 'transition-altitude' in r['unread'], 'PBN-requirements' in r['unread']),
         ({'value': 18000, 'unit': 'FT'}, {'specification': 'RNAV 1', 'sensor': 'GNSS', 'required': True}, False, False), 'read beneath their headings', what='context')


@case('K1177', 'OCR narrative STAR (17): a conflicting context stays unread — two readings of the transition altitude: not kept, said unread, the procedure is still read',
      'K', static=True, tags=('procedure-readers',),
      rule='the user\'s branch v3-eaip-resume (764a7a730): `test_conflicting_context_remains_unread`, invented words')
def k1177(c):
    R = _tools()
    p = pages()
    value = word('18000', 270, 85)
    value['alternatives'] = [{'text': '19000', 'confidence': .99}]
    p[0]['words'] += [word('TRANSITION ALTITUDE', 230, 70, 80), value]
    r = R.read(p)
    c.eq(('transitionAltitude' in r, 'transition-altitude' in r['unread'], len(r['procedures'])), (False, True, 1), 'unread, the procedure kept', what='conflict')


@case('K1178', 'OCR narrative STAR (18): a statement with no heading, or of another kind, is no permission — « RNAV1 GNSS REQUIRED » with no PBN heading, and « RNP1 » under it: no navigation requirement',
      'K', static=True, tags=('procedure-readers',),
      rule='the user\'s branch v3-eaip-resume (764a7a730): `test_unscoped_or_other_navigation_text_is_not_permission`, invented words')
def k1178(c):
    R = _tools()
    p = pages()
    p[0]['words'] += [word('RNAV1 GNSS REQUIRED.', 65, 125, 110)]
    first = 'navigationRequirement' in R.read(p)
    p[0]['words'] += [word('PBN INFO', 100, 110, 40)]
    p[0]['words'][-2]['text'] = 'RNP1 GNSS REQUIRED.'
    c.eq((first, 'navigationRequirement' in R.read(p)), (False, False), 'none in either case', what='navigation')


def _invented_pdf(width=600):
    stream = b'BT /F1 24 Tf 50 700 Td (INVENTED OCR TEXT) Tj ET'
    objects = [b'<< /Type /Catalog /Pages 2 0 R >>', b'<< /Type /Pages /Kids [3 0 R] /Count 1 >>',
               f'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {width} 800] /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>'.encode(),
               b'<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>', b'<< /Length ' + str(len(stream)).encode() + b' >>\nstream\n' + stream + b'\nendstream']
    pdf, offsets = b'%PDF-1.4\n', []
    for i, obj in enumerate(objects, 1):
        offsets.append(len(pdf))
        pdf += str(i).encode() + b' 0 obj\n' + obj + b'\nendobj\n'
    start = len(pdf)
    pdf += b'xref\n0 6\n0000000000 65535 f \n' + b''.join(f'{o:010d} 00000 n \n'.encode() for o in offsets)
    return pdf + b'trailer\n<< /Size 6 /Root 1 0 R >>\nstartxref\n' + str(start).encode() + b'\n%%EOF'


def _through_the_child(width=600):
    """The invented PDF through the REAL child under pdf_guard; raises pdf_guard.PdfError, or returns the guard's answer."""
    import tempfile
    from pathlib import Path
    import pdf_guard
    from aip_capture import staged_pdf
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as temp:
        with staged_pdf(_invented_pdf(width), Path(temp)) as (data, path):
            return pdf_guard.read_text(data, path, count=1, child=ROOT / 'tools' / 'pdf_ocr_words_child.py')


@case('K1179', 'OCR child (1): the REAL bounded child (`pdf_ocr_words_child.py` under `pdf_guard`) reads an invented PDF — the page is rendered and recognised, every word carries an independent second reading and the page says `ocr-unverified`; skipped without the optional OCR libraries',
      'K', static=True, tags=('procedure-readers',),
      rule='the user\'s branch v3-eaip-resume (764a7a730): `test_real_child_on_an_invented_pdf`, invented PDF')
def k1179(c):
    import json
    _tools()
    import pdf_guard
    try:
        pdf_guard.require('ocr')
    except pdf_guard.PdfError as e:
        return c.skip(str(e))
    try:
        got = _through_the_child()
    except pdf_guard.PdfError as e:
        return c.skip(f'the guarded child did not run here ({e.reason})')
    page = json.loads(got['texts'][0])
    c.eq((page['status'], bool(page['words']), all('alternatives' in w for w in page['words'])), ('ocr-unverified', True, True), 'unverified, with words, each with its independent reading', what='child')


@case('K1180', 'OCR child (2): an oversized page (10,000 points wide) is refused BEFORE rendering — the guard says the read failed, nothing is recognised',
      'K', static=True, tags=('procedure-readers',),
      rule='the user\'s branch v3-eaip-resume (764a7a730): `test_oversized_page_is_refused_before_rendering`, invented PDF')
def k1180(c):
    _tools()
    import pdf_guard
    try:
        pdf_guard.require('ocr')
    except pdf_guard.PdfError as e:
        return c.skip(str(e))
    try:
        _through_the_child(10000)
        refused = False
    except pdf_guard.PdfError:
        refused = True
    c.eq(refused, True, 'the page is refused with a read error', what='oversized')


# a stand-in of the same name for the real child: the optional libraries are replaced by fakes in ITS interpreter, then the real child runs as the program
_STAND_IN = """import importlib.metadata, runpy, sys, types
sys.path.insert(0, TOOLS)
import pdf_child, pdf_guard
pdf_child._setup = lambda *a: None
pdf_guard.judge, pdf_guard.BOUNDS_ERROR = (lambda *a: 'ok'), None
importlib.metadata.version = lambda name: '1'
class Page:
    def get_size(self): return SIZE
    def close(self): pass
class Doc:
    def __len__(self): return 1
    def __getitem__(self, n): return Page()
    def close(self): pass
sys.modules['pypdfium2'] = types.SimpleNamespace(PdfDocument=lambda p: Doc())
sys.modules['numpy'] = types.SimpleNamespace(asarray=lambda x: None)
sys.modules['rapidocr_onnxruntime'] = types.SimpleNamespace(RapidOCR=lambda **kw: None)
sys.argv[0] = TOOLS + '/pdf_ocr_words_child.py'
runpy.run_path(sys.argv[0], run_name='__main__')
"""


def _refusal_of(size):
    """(reason, phrase) of the guard for a one-page invented PDF of this size, read through the real OCR child with fake libraries."""
    import tempfile
    from pathlib import Path
    import pdf_guard
    from aip_capture import staged_pdf
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as temp:
        child = Path(temp) / 'pdf_ocr_words_child.py'
        child.write_text(f'TOOLS = {(ROOT / "tools").as_posix()!r}\nSIZE = {size!r}\n' + _STAND_IN, encoding='utf-8')
        with staged_pdf(_invented_pdf(), Path(temp)) as (data, path):
            try:
                pdf_guard.read_text(data, path, count=1, child=child, versions_of=lambda: {m[0]: m[1] for m in pdf_guard.MINIMA})
            except pdf_guard.PdfError as e:
                return e.reason, str(e)
    return 'read', ''


@case('K1332', 'OCR child (3): a page too large for the optical reading is refused WITH ITS CAUSE — the real child ends with its fixed exit code and the guard says « page trop grande pour la lecture optique »; any other stop keeps the general phrase',
      'K', static=True, tags=('procedure-readers',),
      rule='Q-0193 (4 Dec 2026): the refusal of an A3 page stays, and it names its cause; SPEC § 5 octies, « OCR rendered-pixel bound »; fake OCR libraries, invented PDF')
def k1332(c):
    _tools()
    c.eq(_refusal_of((842, 1191)), ('failed', 'page trop grande pour la lecture optique'), 'an A3 page: nine million rendered pixels', what='too large')
    reason, phrase = _refusal_of((10, 10))
    c.eq((reason, 'trop grande' in phrase, 'code 1' in phrase), ('failed', False, True), 'another refusal of the same child (dimensions): the general phrase', what='witness')
