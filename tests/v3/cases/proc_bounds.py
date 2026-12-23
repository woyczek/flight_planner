"""Area K - bounds of the readers of procedure pages against a hostile page (invented rows and an invented PDF reader).

Rules covered
  * K1278 (C11, SOG-0784) the header search of the Spanish SID descriptions (`proc_it_es.parse_es_prose`) stays quick on a long run of spaces;
  * K1279 (C11) `proc_pdf.rows_from_pdf` returns no DEL character, whatever branch decoded the fragment.
  * K1353 to K1356 what the record builder does with a reading (`proc_records.build_pdf_dir`): a refused page (ValueError), `refused` and its bounds, `cells` in `partial`, a layout
    that judges its own positions.
"""
import json
import re
import sys
import time
from unittest.mock import patch

from lib import ROOT, case


def _tools():
    tools = str(ROOT / 'tools')
    if tools not in sys.path:
        sys.path.insert(0, tools)


@case('K1278', 'A long run of spaces after « SALIDA » is refused at once by the Spanish SID reader; irregular spacing reads as single spaces', 'K', static=True,
      tags=('procedure-readers',), rule='SPEC « Bounds required by the security review », C11')
def kb1(c):
    _tools()
    import proc_it_es
    start = time.perf_counter()
    result = proc_it_es.parse_es_prose(['ESPAÑA', 'PISTA 09', 'SALIDA ' + ' ' * 3000 + '1'])
    spent = time.perf_counter() - start
    c.ok(spent < 1.0, f'{spent:.2f} s', 'under 1 s', 'the cost of the header search was cubic in the length of the run', what='time')
    c.eq((result['tables'], len(result['warnings'])), ([], 1), 'no table, and it is said', what='refusal')
    rows = (ROOT / 'tests' / 'v3' / 'fixtures' / 'procedure_readers' / 'es' / 'es_gcza.rows.txt').read_text(encoding='utf-8').splitlines()
    plain = proc_it_es.parse_es_prose(rows)
    c.ge(len(plain['tables']), 1, 'the invented Spanish page is read', what='tables')
    c.eq(proc_it_es.parse_es_prose([r.replace(' ', '   ') for r in rows]), plain, 'a run of spaces counts as one: names, runways, levels and excerpt alike', what='spacing')


class _Page:
    def __init__(self, fragments):
        self.fragments = fragments

    def extract_text(self, visitor_text):
        for line, (font, text) in enumerate(self.fragments):
            visitor_text(text, None, [1, 0, 0, 1, 50, 700 - 20 * line], {'/BaseFont': font}, 10)


class _Reader:
    def __init__(self, fragments):
        self.pages = [_Page(fragments)]


@case('K1279', 'The lines of a PDF page carry no DEL character: plain fragment, shifted font, undecoded glyph names', 'K', static=True,
      tags=('procedure-readers',), rule='SPEC « Bounds required by the security review », C11; invented PDF reader, no library')
def kb2(c):
    _tools()
    import proc_pdf
    shifted = ''.join(chr(ord(ch) - 29) for ch in 'RNAV12') + 'b'      # code 0x62 of a shifted font decodes to DEL
    pages = {'plain fragment': ('/Plain', 'CHARLIE\x7f\x7f\x7fDELTA', 'CHARLIE DELTA'),
             'shifted font': ('/Shifted', shifted, 'RNAV12'),
             'glyph names left undecoded': ('/Glyphs', '/g1 ECHO\x7f\x01\x01FOXTROT', '/g1 ECHO FOXTROT')}
    for what, (font, text, expected) in pages.items():
        rows = proc_pdf.rows_from_pdf(None, 0, _Reader([(font, text)]))
        c.ok('\x7f' not in ''.join(rows), ascii(rows), 'no DEL', what=what)
        c.eq(rows, [expected], 'the words stay, the unreadable characters are spaces', what=what)


# ------------------------------------------------------------------------------------------------ what the caller of a reader does (SPEC « What a procedure reader did not keep »)
CALLER = 'invented-caller'
CYCLE = '2026-11-26'
NOT_READ = 'lecture non fiable, refusée'


def _table(name, placed=True, **extra):
    """One invented table of two legs, IF then TF with a printed distance; `placed`: the reader gives the positions."""
    at = [(43.0, 5.0), (43.083333, 5.0)] if placed else [(None, None), (None, None)]
    legs = [{'id': ident, 'leg': leg, 'lat': lat, 'lon': lon, 'alt': None, 'kt': None, 'crs': None, 'over': False, 'remark': '', **({'nm': 5.0} if leg == 'TF' else {})}
            for ident, leg, (lat, lon) in zip(('ZZAAA', 'ZZBBB'), ('IF', 'TF'), at)]
    return {'title': name, 'kind': 'APP', 'name': name, 'runways': ['09'], 'transition': None, 'legs': legs, **extra}


def _reading(*tables, warnings=(), **extra):
    return {'kind': 'APP', 'tables': list(tables), 'warnings': list(warnings), **extra}


def _build(pages, reader, **fields):
    """`proc_records.build_pdf_dir` over invented pages, read by an invented layout put first in the list for the time of the call. A page is [« INVENTED CALLER », a word, …]."""
    _tools()
    import proc_layouts as L
    import proc_records as P
    entry = L.Layout(CALLER, lambda rows: bool(rows) and rows[0] == 'INVENTED CALLER', reader, **fields)
    with patch.object(L, 'LAYOUTS', [entry, *L.LAYOUTS]), patch.dict(L.BY_NAME, {CALLER: entry}), patch.dict(L.PARSERS, {CALLER: reader}), patch.dict(L.KNOWN_FINGERPRINTS, {CALLER: set()}):
        return P.build_pdf_dir('ZZZZ', sorted(pages), lambda name: pages[name], CYCLE)


def _page(word, *more):
    return ['INVENTED CALLER', word, *more]


def _states(doc):
    return [(f['file'], f.get('page'), f['ok'], f.get('reason')) for f in doc['formats']]


@case('K1353', 'A reader that refuses a page (ValueError) refuses that page alone: the other pages of the aerodrome are read, the page is said « unreliable reading, refused », the text of the exception goes nowhere', 'K', static=True,
      tags=('procedure-readers',), rule='SPEC § 5 octies « What a procedure reader did not keep »: a refused page; invented layout and pages')
def kb3(c):
    def reader(rows):
        if rows[1] == 'HOSTILE':
            raise ValueError('INVENTED-EXCEPTION-TEXT')
        return _reading(_table(rows[1]))
    doc = _build({'a.pdf': [_page('HOSTILE'), _page('ALPHA')], 'b.pdf': [_page('BRAVO')]}, reader)
    c.eq([p['name'] for p in doc['procedures']], ['ALPHA', 'BRAVO'], 'the pages after the refused one, of the same document and of the next, are read', what='records')
    c.eq(_states(doc), [('a.pdf', 1, False, 'refused'), ('a.pdf', 2, True, None), ('b.pdf', 1, True, None)], 'one page is not read, with its code', what='pages')
    c.eq(doc['formats'][0]['problems'], [NOT_READ], 'the problem of the page is a sentence of the caller', what='problem')
    c.ok(f'a.pdf p.1: NON lue, {NOT_READ}' in doc['warnings'] and 'INVENTED-EXCEPTION-TEXT' not in json.dumps(doc), str(doc['warnings']),
         'the warning says the page; the text of the exception is neither in the file nor in a warning', what='warning')
    import proc_records as P
    c.eq(P.stats_of(doc['formats'], 2)['reasons'], [['refused', 1]], 'the count of the reading carries the code', what='stats')

    def broken(rows):
        raise KeyError('invented defect')
    try:
        _build({'a.pdf': [_page('ALPHA')]}, broken)
        got = 'read'
    except KeyError:
        got = 'KeyError'
    c.eq(got, 'KeyError', 'an error that is no refusal is a defect: it is not caught', what='defect')


@case('K1354', '`refused`: a page that names a route it did not return is not counted as read and keeps its other tables; beyond 128 names of 64 printable single-spaced characters the whole page is refused; the code has its words', 'K', static=True,
      tags=('procedure-readers',), rule='SPEC § 5 octies, `refused`; page code « refused » (words of the ergonomist, 4 Dec 2026); invented layout and pages')
def kb4(c):
    def run(refused, *tables, warnings=()):
        return _build({'a.pdf': [_page('ONE')]}, lambda rows: _reading(*tables, warnings=warnings, refused=refused))
    doc = run(['ZULU 1A', 'ZULU 2A'], _table('ALPHA'))
    c.eq(([p['name'] for p in doc['procedures']], _states(doc)), (['ALPHA'], [('a.pdf', 1, False, 'refused')]), 'the other table is kept, the page is not counted as read', what='one table kept')
    c.ok(f'a.pdf p.1: routes reconnues non rendues : 2 ({NOT_READ})' in doc['warnings'], str(doc['warnings']), 'a warning counts the routes not returned', what='warning')
    doc = run(['ZULU 1A'], warnings=['table NON retenue : invented'])
    c.eq((doc['procedures'], _states(doc), doc['formats'][0]['problems'][0]), ([], [('a.pdf', 1, False, 'refused')], f'routes reconnues non rendues : 1 ({NOT_READ})'),
         'a page with no table, whatever else failed on it, carries the code « refused »', what='no table')
    doc = run([], _table('ALPHA'))
    c.eq(_states(doc), [('a.pdf', 1, True, None)], 'an empty list changes nothing', what='empty')
    doc = run(['Z' * 64] * 128, _table('ALPHA'))
    c.eq((len(doc['procedures']), _states(doc)[0][2:]), (1, (False, 'refused')), 'at the bounds the page is taken: 128 names of 64 characters', what='at the bounds')
    beyond = {'129 names': ['Z'] * 129, 'a name of 65 characters': ['Z' * 65], 'an empty name': [''], 'two spaces': ['ZULU  1A'], 'a space at an end': ['ZULU 1A '],
              'a line break': ['ZULU\n1A'], 'a format character': ['ZULU‮1A'], 'a number': [1], 'a text instead of a list': 'ZULU 1A', 'None': None}
    for what, refused in beyond.items():
        doc = run(refused, _table('ALPHA'))
        c.eq((doc['procedures'], _states(doc), doc['warnings']), ([], [('a.pdf', 1, False, 'refused')], [f'a.pdf p.1: NON lue, {NOT_READ}']),
             'the whole page is refused, the list is never cut and nothing of it is repeated', what=what)
    import proc_geometry as G
    c.eq(('refused' in G.PAGE_CODES, G.phrase('refused')), (True, NOT_READ), 'a page code with its console phrase', what='code')
    words = (ROOT / 'frame/aerodb/catalogue.js').read_text(encoding='utf-8')
    words = words[words.index('const READ_REASONS = {'):]
    said = re.findall(r"'([^']+)'", words[words.index('    refused: ['):].split(']')[0])
    c.eq(said, [NOT_READ, 'unreliable reading, refused', 'Lesung nicht verlässlich, abgelehnt', 'lectura no fiable, rechazada'], 'the four languages of the screen', what='words')
    bounded = (ROOT / 'frame/aerodb/proc_source.js').read_text(encoding='utf-8')      # the closed list moved from aerodb.js to proc_source.js (the ceiling I65, 23 Dec 2026)
    bounded = bounded[bounded.index('const NONE_READ_CODES'):].split(']')[0]
    c.ok("'refused'" in bounded, bounded, 'the code passes the closed list of the « nothing read » failure', what='nothing read')


@case('K1355', '`cells` in the unread labels of a table puts its record, and that record only, in doubt with the code `unread`; the page stays counted as read and the warnings of the reader stay', 'K', static=True,
      tags=('procedure-readers',), rule='SPEC § 5 octies, `partial`: the closed list of the labels on which the caller acts; invented layout and pages')
def kb5(c):
    cells = {'read': ['legs'], 'unread': ['minima', 'cells']}
    doc = _build({'a.pdf': [_page('ONE')]}, lambda rows: _reading(_table('ALPHA', partial=cells), _table('BRAVO', partial={'read': ['legs'], 'unread': ['minima']}), _table('CHARLIE'),
                                                                warnings=['ALPHA: ZZBBB unread altitude cell: 5000']))
    c.eq([(p['name'], p['status'], p.get('doubt')) for p in doc['procedures']], [('ALPHA', 'doubt', 'unread'), ('BRAVO', 'check', None), ('CHARLIE', 'check', None)],
         'only the table that says `cells` is in doubt; another label makes no doubt', what='records')
    c.eq((doc['procedures'][0]['partial'], _states(doc)), (cells, [('a.pdf', 1, True, None)]), 'the labels stay on the record; the page is read', what='kept')
    marked = [w for w in doc['warnings'] if 'À VÉRIFIER, valeurs de la table non lues' in w]
    c.eq((len(marked), 'a.pdf p.1: ALPHA: ZZBBB unread altitude cell: 5000' in doc['warnings']), (1, True), 'one line for the record in doubt, beside the warning of the reader', what='warnings')


@case('K1356', 'A layout that judges its own positions never takes a point from the free coordinate list of the aerodrome; another layout still does', 'K', static=True,
      tags=('procedure-readers',), rule='SPEC § 5 octies, `own_positions`; invented layout, pages and coordinates')
def kb6(c):
    pages = {'a.pdf': [_page('ONE')], 'list.pdf': [['ZZAAA 43 00 00.0N 005 00 00.0E', 'ZZBBB 43 05 00.0N 005 00 00.0E']]}
    got = {}
    for own in (False, True):
        doc = _build(pages, lambda rows: _reading(_table('ALPHA', placed=False)), positions='required', own_positions=own)
        record = doc['procedures'][0]
        got[own] = ([(p['lat'] is None, p.get('coords_from')) for p in record['points']], record['status'], record.get('doubt'))
    c.eq(got[False], ([(False, 'liste'), (False, 'liste')], 'check', None), 'the witness: a layout without the field is completed from the list, as before', what='free list')
    c.eq(got[True], ([(True, None), (True, None)], 'doubt', 'unresolved'), 'the points its reader did not place stay without position, and the record says it', what='own positions')

    def one(rows):
        table = _table('ALPHA', placed=False)
        table['legs'][0].update(lat=43.0, lon=5.0)
        return _reading(table)
    record = _build(pages, one, positions='required', own_positions=True)['procedures'][0]
    c.eq([(p['lat'], p.get('coords_from')) for p in record['points']], [(43.0, None), (None, None)], 'what the reader placed stays as it gave it', what='placed')
