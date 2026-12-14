"""Area K - the inline serial coding tables, BRANCHED (the layout `serial-inline`, the first State is Croatia; 3 December 2026): the coordinator `tools/proc_serial_read.py` joins the physical cells of a page
(tools/pdf_charboxes_child.py, proc_serial_positions, proc_inline_tab) with the coordinate tables of the documents of the same aerodrome (proc_point_table). Every page, name and coordinate is INVENTED
(`tests/v3/fixtures/procedure_readers/hr/`); no real document, no network.

Rules covered
  * K1260 every point of the route resolved: the STAR is complete (« check », no doubt); K1261 one point not found, or found only in a list that proves nothing: the STAR is kept, « doubt, unresolved ».
  * K1262 a page whose cells are not read is said unread - never a second reading from the text rows; K1263 the bounds of the child and of its answer; K1264 the whole path on an invented PDF.
  * K1265 the register: « done » covers the PAIR (the table and the annex of coordinates); K1266 the catalogue announces the layout that the register attaches to the State.
  * K1267 the cost of a page and of an aerodrome is bounded: numbered rows, the first read abandoned on time, a number too large, a name copied into a warning.
"""
import json
import sys
import tempfile
from pathlib import Path

from lib import ROOT, case

FIXTURES = ROOT / 'tests' / 'v3' / 'fixtures' / 'procedure_readers' / 'hr'
CODING, POINTS = 'LD_AD_2_LDZZ_INVENTED_STAR.pdf', 'LD_AD_2_LDZZ_INVENTED_POINTS.pdf'
RULE = 'The ergonomist through the relay, 3 Dec 2026: « FINI » means usable - a STAR without position is « started »; it is « done » when every point of its route is resolved, by its own coordinates or by a junction with the ENR 4.4 points of the State; an invented case proves both directions'


def _tools():
    tools = str(ROOT / 'tools')
    if tools not in sys.path:
        sys.path.insert(0, tools)
    import proc_records
    import proc_serial_read
    return proc_records, proc_serial_read


def rows(name):
    return (FIXTURES / name).read_text(encoding='utf-8').split('\n')


def cells():
    return json.loads((FIXTURES / 'hr_star.cells.json').read_text(encoding='utf-8'))


def payload(table=None):
    """The boxes of the characters of an invented page that prints `table` (rows of thirteen cells) under the thirteen headings."""
    _tools()
    from proc_serial_positions import LABELS
    chars = []

    def line(value, x, y):
        start = x - 2 * len(value)
        for i, ch in enumerate(value):
            chars.append({'text': ch, 'bbox': [start + 4 * i, y - 3, start + 4 * i + 3, y + 3]})
    for j, label in enumerate(LABELS):
        line(label, 50 + 45 * j, 500)
    for i, row in enumerate(table or cells()):
        for j, text in enumerate(row):
            if j == 5 and ' ' in text:
                first, second = text.split(' ', 1)
                line(first, 50 + 45 * j, 450 - 30 * i)
                line(second, 50 + 45 * j, 439 - 30 * i)
            else:
                line(text, 50 + 45 * j, 450 - 30 * i)
    return {'schema': 1, 'chars': chars}


def build(points=None, cells_of='invented', coding=None, extra=None):
    """The file of the invented aerodrome LDZZ: a coding document and a document of coordinates, as the EAD gives them."""
    R, S = _tools()
    pages = {CODING: [coding or rows('hr_star.rows.txt')], POINTS: [rows('hr_points.rows.txt') if points is None else points]}
    pages.update(extra or {})
    if cells_of == 'invented':
        def cells_of(name, index):
            return payload()
    return R.build_pdf_dir('LDZZ', sorted(pages), lambda name: pages[name], '2026-11-26', cells_of)


def table_of(*lines):
    return ['Waypoint coordinates', 'Waypoint name WGS-84 latitude WGS-84 longitude', *lines]


A, B = 'ZZXAA 450000.00N 0150000.00E', 'ZZXAB 450154.72N 0151142.97E'


@case('K1260', 'Inline coding tables, branched (1): EVERY point of the route resolved by the coordinate table of another document of the aerodrome - the STAR is complete: status « check », no doubt, the printed level, speed and courses, and no page of the aerodrome is left unread',
      'K', static=True, tags=('procedure-readers', 'source-atlas'), rule=RULE)
def k1260(c):
    R, S = _tools()
    import proc_layouts as L
    c.eq(L.detect_layout(rows('hr_star.rows.txt')), 'serial-inline', 'the page is recognised as the inline serial table, before the ICAO table that its words would also satisfy', what='layout')
    doc = build()
    p = doc['procedures']
    c.eq([(x['id'], x['kind'], x['runways'], x['status'], x.get('doubt')) for x in p], [('LDZZ.STAR.ZZXAB1A.RW27', 'STAR', ['27'], 'check', None)], 'one STAR, complete', what='procedure')
    c.eq([(q['id'], q['lat'], q['lon'], q.get('coords_from'), q['leg']) for q in p[0]['points']],
         [('ZZXAA', 45.0, 15.0, 'liste', 'IF'), ('ZZXAB', 45.031867, 15.195269, 'liste', 'TF')], 'each point has the position that the table prints, joined by its identifier, and says where it comes from', what='positions')
    b = p[0]['points'][1]
    c.eq((b['crs'], b['trk'], b['nm'], b['alt'], b['kt']), (83.0, 77.0, 8.5, {'type': 'min', 'ft': 7000}, 210), 'the printed courses, distance, level and speed', what='leg')
    c.eq(sorted((f['file'], f['layout'], f['ok']) for f in doc['formats']), [(POINTS, 'point-list', True), (CODING, 'serial-inline', True)], 'both documents are read: nothing of the aerodrome is said unread', what='formats')
    stats = R.stats_of(doc['formats'], len(p))
    c.eq((stats['read'], stats['rejected'], stats['doubt']), (2, 0, 0), 'the counts of the screen: two pages read, nothing rejected, nothing to check', what='counts')


@case('K1261', 'Inline coding tables, branched (2): ONE point not found leaves the STAR « started » - kept, « doubt, unresolved », the missing point without position; a table that prints no WGS-84, an identifier at two positions and a free list outside a coordinate table give no position either; a table page that no reader knows stays unread',
      'K', static=True, tags=('procedure-readers', 'source-atlas'), rule=RULE)
def k1261(c):
    R, S = _tools()

    def outcome(points, **kw):
        doc = build(points, **kw)
        x = doc['procedures'][0]
        return x['status'], x.get('doubt'), [q['lat'] is not None for q in x['points']], doc
    status, doubt, placed, doc = outcome(table_of(A))
    c.eq((status, doubt, placed), ('doubt', 'unresolved', [True, False]), 'the point that no table prints stays without position and the STAR says it', what='missing')
    c.ok(any('positions non résolues' in w and 'ZZXAB' in w for w in doc['warnings']), str(doc['warnings']), 'the warning names the point', what='warning')
    c.eq(outcome(['Waypoint coordinates', 'Name Latitude Longitude', A, B])[:3], ('doubt', 'unresolved', [False, False]), 'a table that prints no datum places nothing: nothing is supposed', what='datum')
    status, doubt, placed, doc = outcome(table_of(A, B, 'ZZXAB 460000.00N 0160000.00E'))
    c.eq((status, doubt, placed, sum('ZZXAB' in w and 'deux positions' in w for w in doc['warnings'])), ('doubt', 'unresolved', [True, False], 1), 'an identifier printed at two positions is not chosen', what='conflict')
    c.eq(outcome([A, B])[:3], ('doubt', 'unresolved', [False, False]), 'a list outside a coordinate table, which the free reader of other layouts would take, places nothing here', what='free list')
    c.eq(outcome(table_of(A), coding=rows('hr_star.rows.txt') + [B])[:3], ('doubt', 'unresolved', [True, False]), 'nor does a line of the coding page itself', what='coding page')
    unknown = ['SOME OTHER CODING TABLE', 'Designator Path Terminator'] + ['x'] * 10
    doc = build(extra={POINTS: [rows('hr_points.rows.txt'), unknown]})
    c.eq([(f['page'], f['layout'], f['ok']) for f in doc['formats'] if f['file'] == POINTS], [(1, 'point-list', True), (2, None, False)], 'in the document of coordinates, a page with a table that no reader knows is still said unread', what='other table')


@case('K1262', 'Inline coding tables, branched (3): a page whose CELLS are not read is said unread - no reader of cells, a refusal of the child, columns that are not those of the table, a page that names both SID and STAR - and nothing is read a second time from the text rows; past the cap of the pages of one aerodrome, nothing is opened',
      'K', static=True, tags=('procedure-readers',), rule=RULE)
def k1262(c):
    R, S = _tools()

    def refused(*a, **kw):
        doc = build(*a, **kw)
        f = next(f for f in doc['formats'] if f['file'] == CODING)
        return len(doc['procedures']), f['ok'], any('NON retenue' in x for x in f['problems'])

    def failing(name, index):
        raise S.CellsError(S.TIMED_OUT)
    c.eq(refused(cells_of=None), (0, False, True), 'without a reader of cells the page is unread', what='no cells')
    c.eq(refused(cells_of=failing), (0, False, True), 'a refusal of the child is said, with its fixed sentence', what='timeout')
    c.eq(build(cells_of=failing)['formats'][-1]['reason'], 'timeout', 'a read abandoned on time keeps the code of the screen', what='code')
    c.eq(refused(cells_of=lambda name, index: {'schema': 1, 'chars': [{'text': 'x', 'bbox': [0, 0, 1, 1]}]}), (0, False, True), 'a page without the thirteen headings is unread', what='columns')
    c.eq(refused(coding=['INVENTED STANDARD DEPARTURE RWY 27'] + rows('hr_star.rows.txt')), (0, False, True), 'a page that names SID and STAR is not guessed', what='kind')
    bad = cells()
    bad[1][9] = '+7?00'
    c.eq(refused(cells_of=lambda name, index: payload(bad)), (0, False, True), 'one unread cell refuses its whole procedure, and the page says it', what='cell')
    with tempfile.TemporaryDirectory() as data:
        cells_of = S.reader(data, data)
        said = []
        for n in range(S.MAX_CELL_PAGES + 1):
            try:
                cells_of('absent.pdf', n)
            except S.CellsError as e:
                said.append(str(e))
        c.eq((len(said), said[-1], S.OVER_PAGES not in said[:-1]), (S.MAX_CELL_PAGES + 1, S.OVER_PAGES, True), 'the page after the cap is refused before anything is opened', what='cap')
        c.eq(list(Path(data).rglob('*.pdf')), [], 'nothing is left under data/local/upload/', what='copies')


@case('K1263', 'Inline coding tables, branched (4): the bounds of the child of the character boxes (condition C5) - one page a call, the version of PDFium judged against the declared bounds, a dense page split in bodies that the guard does not cut, joined again by the coordinator; a body that is not the expected JSON, or more than fifty thousand characters, is refused',
      'K', static=True, tags=('procedure-readers',), rule='Condition C5 of Sécurisation (3 Dec 2026) on the first branching of the child of the character boxes')
def k1263(c):
    import subprocess
    R, S = _tools()
    import pdf_charboxes_child as K
    import pdf_guard as G
    one = {'text': 'A', 'bbox': [1.0, 2.0, 3.0, 4.0]}
    parts = K.bodies([one] * 5000, 20_000)
    c.ok(len(parts) > 1 and max(len(p) for p in parts) <= 20_000, str((len(parts), max(len(p) for p in parts))), 'each body is within the bound of the guard', what='split')
    c.eq(len(S.payload_of({'texts': parts})['chars']), 5000, 'and the coordinator joins them: no character is lost', what='join')
    c.eq(K.bodies([], 100), ['{"schema":1,"chars":[]}'], 'an empty page is one empty body', what='empty')
    for what, call in (('a box too long for a body', lambda: K.bodies([one], 30)), ('no character', lambda: S.payload_of({'texts': K.bodies([], 100)})),
                       ('more than fifty thousand', lambda: S.payload_of({'texts': K.bodies([one] * 50_001, 200_000)})), ('a cut body', lambda: S.payload_of({'texts': [parts[0][:-5]]})),
                       ('another schema', lambda: S.payload_of({'texts': ['{"schema":true,"chars":[]}']})), ('a number that is not finite', lambda: S.payload_of({'texts': ['{"schema":1,"chars":[NaN]}']}))):
        try:
            call()
            c.ok(False, what, 'refused', what=what)
        except ValueError:
            c.ok(True, what, 'refused', what=what)
    with tempfile.TemporaryDirectory() as tmp:
        for pages in (('0', '2'), ('1', '1'), ('-1', '0')):
            r = subprocess.run([sys.executable, '-I', str(ROOT / 'tools' / 'pdf_charboxes_child.py'), 'absent.pdf', str(Path(tmp) / 'out.json'), *pages, '200000', '[]'], capture_output=True, cwd=tmp, timeout=60)
            c.ok(r.returncode != 0 and b'native page bound' in r.stderr and not (Path(tmp) / 'out.json').exists(), r.stderr.decode('utf-8', 'replace')[-200:], 'the child reads one page a call, refused before any library is loaded', what='pages ' + ' '.join(pages))
    source = (ROOT / 'tools' / 'pdf_charboxes_child.py').read_text(encoding='utf-8')
    c.ok("pdf_guard.check_library('pypdfium2')" in source and source.index("check_library('pypdfium2'") < source.index('import pypdfium2 as F'), 'child', 'the version is judged (pdf_guard.check_library: one judgement for every native child, a dedicated exit code, SOG-0754) before PDFium is imported', what='version')
    c.eq([g['id'] for g in G.GROUPS for p in g['packages'] if p[0] == 'pypdfium2'], ['pdf'], 'PDFium has its bounds in the group of PDF reading, installed by the same question (condition C7)', what='group')


def invented_pdf(path, table):
    """A one-page PDF (Courier) that prints the thirteen headings and `table`, each cell centred under its heading."""
    from proc_serial_positions import LABELS
    body = ['BT', '/F1 5 Tf']

    def put(text, x, y):
        if text:
            escaped = text.replace('\\', '\\\\').replace('(', '\\(').replace(')', '\\)')
            body.append(f'1 0 0 1 {x - 1.5 * len(text):.2f} {y} Tm ({escaped}) Tj')
    for j, label in enumerate(LABELS):
        put(label, 50 + 55 * j, 500)
    for i, row in enumerate(table):
        for j, text in enumerate(row):
            if j == 5 and ' ' in text:
                first, second = text.split(' ', 1)
                put(first, 50 + 55 * j, 450 - 30 * i)
                put(second, 50 + 55 * j, 439 - 30 * i)
            else:
                put(text, 50 + 55 * j, 450 - 30 * i)
    body.append('ET')
    stream = '\n'.join(body).encode('cp1252')
    objects = [b'<< /Type /Catalog /Pages 2 0 R >>', b'<< /Type /Pages /Kids [3 0 R] /Count 1 >>',
               b'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 842 595] /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>',
               b'<< /Type /Font /Subtype /Type1 /BaseFont /Courier /Encoding /WinAnsiEncoding >>',
               b'<< /Length %d >>\nstream\n' % len(stream) + stream + b'\nendstream']
    out, offsets = bytearray(b'%PDF-1.4\n'), []
    for i, o in enumerate(objects, 1):
        offsets.append(len(out))
        out += b'%d 0 obj\n' % i + o + b'\nendobj\n'
    start = len(out)
    out += b'xref\n0 %d\n0000000000 65535 f \n' % (len(objects) + 1) + b''.join(b'%010d 00000 n \n' % n for n in offsets)
    out += b'trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n' % (len(objects) + 1, start)
    Path(path).write_bytes(bytes(out))


@case('K1264', 'Inline coding tables, branched (5): the whole path on an INVENTED PDF - the document of the cache is copied under data/local/upload/, read by the bounded child through pdf_guard, the thirteen columns are measured, the STAR is complete, and the copy is removed',
      'K', static=True, tags=('procedure-readers',), rule=RULE)
def k1264(c):
    R, S = _tools()
    import pdf_guard as G
    have = G.versions(['pypdf', 'pypdfium2'])
    if any(G.judge(n, v) != 'ok' for n, v in have.items()):
        c.ok(True, str(have), 'the optional PDF libraries are not installed in their bounds on this workstation: the path is not played here', what='libraries')
        return
    with tempfile.TemporaryDirectory() as data:
        folder = Path(data) / 'local' / 'ead' / 'cache' / 'LDZZ'
        folder.mkdir(parents=True)
        invented_pdf(folder / CODING, cells())
        pages = {CODING: [rows('hr_star.rows.txt')], POINTS: [rows('hr_points.rows.txt')]}
        doc = R.build_pdf_dir('LDZZ', sorted(pages), lambda name: pages[name], '2026-11-26', S.reader(data, folder))
        c.eq([(x['id'], x['status'], x.get('doubt'), [q['id'] for q in x['points']]) for x in doc['procedures']], [('LDZZ.STAR.ZZXAB1A.RW27', 'check', None, ['ZZXAA', 'ZZXAB'])], 'the STAR of the invented PDF, complete', what='procedure' + str(doc['warnings'])[:300])
        c.eq(sorted(p.name for p in (Path(data) / 'local' / 'upload').iterdir()), [], 'the copy given to the guard is removed', what='copy')


@case('K1265', 'Inline coding tables, branched (6): the register covers the PAIR - Croatia is « done » for STAR because the reader of the table AND the reader of the annex of coordinates are attached; without the annex the same State is « started », 0 of 1, STAR not read; an annex that is not one is a problem of the register',
      'K', static=True, tags=('procedure-readers', 'registry', 'source-atlas'), rule=RULE)
def k1265(c):
    _tools()
    import proc_readers as R
    from aip.progress import derive_procedures
    reference = {'hr': {'procedures': {'STAR': 1}}}
    entry = next(e for e in R.READERS if e['id'] == 'ead-hr')

    def line(e):
        row = derive_procedures([e], reference)['hr']
        return row['state'], row['cause'], row['done'], row['n'], row['read'], row['unread'], R.kinds_of('hr', [e])
    c.eq((entry['positions'], entry['annex']), ('annex', 'proc_point_table'), 'the entry of Croatia names its annex', what='entry')
    c.eq(line(entry), ('up-to-date', 'all-read', 1, 1, ['STAR'], [], ('STAR',)), 'with the pair: STAR done', what='pair')
    alone = {k: v for k, v in entry.items() if k != 'annex'}
    c.eq(line(alone), ('to-resume', 'kinds-unread', 0, 1, [], ['STAR'], ()), 'without the annex: started, STAR not read', what='table alone')
    c.eq(derive_procedures([alone], {})['hr']['state'], 'to-resume', 'with no chart in the reference it stays started, never done', what='no reference')
    c.eq(R.register_problems([dict(entry, annex='something')]), ['annex-unknown:ead-hr'], 'an annex that is not a reader of the closed list', what='unknown')
    c.eq(line(dict(entry, annex='something'))[6], (), 'and proves no kind', what='unknown kinds')
    held = json.loads((ROOT / 'frame' / 'aerodb' / 'reader_progress.json').read_text(encoding='utf-8'))['procedures']['states']['hr']
    c.eq((held['state'], held['read'], held['source']), ('up-to-date', ['STAR'], 'ead-hr'), 'the table of the repository says it', what='file')


@case('K1266', 'Inline coding tables, branched (7): the catalogue of EAD Basic announces for Croatia the layout that the register of the readers attaches to that State and that recognises its page - not the ICAO table, which no entry of the register attaches to it',
      'K', static=True, tags=('procedure-readers', 'registry'),
      rule='The ergonomist through the relay, 3 Dec 2026: the false announcement of the catalogue is corrected in this lot, with a case red before')
def k1266(c):
    import re
    _tools()
    import proc_layouts as L
    import proc_readers as R
    text = (ROOT / 'frame' / 'aerodb' / 'catalogue.js').read_text(encoding='utf-8')
    m = re.search(r"\bLD:\s*\{[^}]*outcome:\s*'read',\s*layout:\s*'([a-z-]+)'", text)
    attached = sorted(name for e in R.READERS if 'LD' in e.get('prefixes', ()) for name in e['layouts'])
    c.eq((m.group(1) if m else None, attached), ('serial-inline', ['serial-inline']), 'one layout, said alike by the catalogue and by the register', what='announcement')
    c.eq(L.detect_layout(rows('hr_star.rows.txt')), m.group(1) if m else None, 'and it is the one that recognises the page', what='page')


@case('K1267', 'Inline coding tables, branched (8): the cost is bounded - a page of more than two hundred numbered rows is refused before the characters are assigned to them, a coordinate too large for a float is a refused character, the first read abandoned on time stops the aerodrome, and a name copied into a warning is cut',
      'K', static=True, tags=('procedure-readers',), rule='Review of Sécurisation (3 Dec 2026): the assignment of the characters is characters x rows in the launcher; measured by them at 26 s a page at 8,000 rows, so refused over 200')
def k1267(c):
    _R, S = _tools()
    import pdf_guard as G
    import proc_inline_tab as T
    import proc_serial_positions as Q

    def page(count):
        chars = [{'text': x['text'], 'bbox': [x['bbox'][0], x['bbox'][1] + 2500, x['bbox'][2], x['bbox'][3] + 2500]} for x in payload()['chars'] if x['bbox'][1] > 480]
        for i in range(count):
            for k, ch in enumerate(f'{i + 1:03d}'):
                y = 2970 - 12 * i
                chars.append({'text': ch, 'bbox': [44 + 4 * k, y - 3, 47 + 4 * k, y + 3]})
        return {'schema': 1, 'chars': chars}

    def refusal(call):
        try:
            return len(call())
        except Exception as e:      # the class is the fact: a refusal is a ValueError, never another error up to the caller
            return type(e).__name__
    c.eq((refusal(lambda: Q.cells(page(200))), refusal(lambda: Q.cells(page(201)))), (200, 'ValueError'), 'two hundred numbered rows are read, one more refuses the page', what='rows')
    huge = {'schema': 1, 'chars': [{'text': 'A', 'bbox': [0, 0, 10 ** 400, 1]}]}
    c.eq(refusal(lambda: Q.cells(huge)), 'ValueError', 'a coordinate too large to be a float is a refused character', what='huge')
    bad = [['020', 'ZZ' * 2000, 'TF', 'ZZXAB', '-', '?', '-', '-', '-', '-', '-', '-', '']]
    c.ok(all(len(w) <= 120 for w in T.parse_cells(bad, 'STAR', ['27'])['warnings']), str(T.parse_cells(bad, 'STAR', ['27'])['warnings'])[:200], 'the name of a refused block is cut in its warning', what='warning')
    calls = []

    def slow(*a, **kw):
        calls.append(1)
        raise G.PdfError('timeout', 'invented')
    kept = G.read_text, G.judge, G.versions
    try:
        G.read_text, G.judge, G.versions = slow, lambda *a: 'ok', lambda names: {n: '1' for n in names}
        with tempfile.TemporaryDirectory() as data:
            (Path(data) / 'invented.pdf').write_bytes(b'%PDF-1.4 invented')
            cells_of = S.reader(data, data)
            said = []
            for n in range(3):
                try:
                    cells_of('invented.pdf', n)
                except S.CellsError as e:
                    said.append(str(e))
            left = list((Path(data) / 'local').rglob('*.pdf'))
    finally:
        G.read_text, G.judge, G.versions = kept
    c.eq((len(calls), said, left), (1, [S.TIMED_OUT] * 3, []), 'one child for the aerodrome once it ran out of time; every page says the same fixed sentence', what='timeout')

