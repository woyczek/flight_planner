"""Area K - bounds of the readers of procedure pages against a hostile page (invented rows and an invented PDF reader).

Rules covered
  * K1278 (C11, SOG-0784) the header search of the Spanish SID descriptions (`proc_it_es.parse_es_prose`) stays quick on a long run of spaces;
  * K1279 (C11) `proc_pdf.rows_from_pdf` returns no DEL character, whatever branch decoded the fragment.
"""
import sys
import time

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
