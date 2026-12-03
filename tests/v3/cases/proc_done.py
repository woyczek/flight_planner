"""Area K - a State that the layer « Procédures » says DONE reads its procedures on its invented pages, THROUGH DETECTION (the ergonomist, through the relay, 3 December 2026).

K797 reads each page by NAMING its layout: it cannot see a detector placed earlier in `LAYOUTS` that takes the page. A delivery did that to a State: the progress still said « up-to-date », and nothing was read. Here each
page goes the way the suite reads it: detection first, then the record builder of the reader.

Rules covered
  * K1280 every kind that an entry of `proc_readers.READERS` declares gives at least one procedure from the invented pages of that entry, through detection; every kind that a State said done reads is among them; and
    the case sees an entry whose page another layout takes.
"""
import json
import sys
from unittest.mock import patch

from lib import ROOT, case

FIXTURES = ROOT / 'tests' / 'v3' / 'fixtures' / 'procedure_readers'
KIND = {'SID': 'SID', 'STAR': 'STAR', 'APP': 'IAC'}      # what the readers call a kind -> the closed list of the register
CYCLE = '2026-11-26'


def _tools():
    tools = str(ROOT / 'tools')
    if tools not in sys.path:
        sys.path.insert(0, tools)


def kinds_read(entry):
    """The kinds that the invented pages of a register entry give when they go the way the suite reads them. A reader that has no path here gives nothing: the branching of a new family writes its path."""
    _tools()
    import proc_layouts as L
    if entry['reader'] == 'proc_cifp':      # one ARINC 424 file, no page to detect
        import proc_cifp
        with open(ROOT / 'frame' / 'aerodb' / 'test' / 'fixtures' / 'cifp' / 'KSEA_subset.arinc', encoding='latin-1') as handle:
            docs, _ = proc_cifp.parse(line.rstrip('\r\n') for line in handle)
        return {KIND[p['id'].split('.')[1]] for p in docs['KSEA']['procedures']}
    if entry.get('positions') == 'annex':      # a pair: the pages, the cells and the coordinate table go together; a procedure to check proves nothing here
        if entry['id'] != 'ead-hr':
            return set()
        from cases.proc_serial_inline import build
        return {KIND[p['kind']] for p in build()['procedures'] if p['status'] == 'check'}
    if entry['reader'] not in ('proc_layouts', 'proc_se', 'proc_sia'):
        return set()
    import proc_records
    import proc_sia
    icao = entry['prefixes'][0][:2] + 'ZZ'
    found = set()
    for folder in entry['fixtures']:
        for page in sorted((FIXTURES / folder).rglob('*.rows.txt')):
            lines = page.read_text(encoding='utf-8').split('\n')
            if L.detect_layout(lines) not in entry['layouts']:
                continue      # an annex or a page of another layout; a page that another layout TAKES ends here too, and its kind is then missing
            if entry['reader'] == 'proc_sia':
                doc = proc_sia.build_aerodrome(icao, [f'AD_2_{icao}_DATA_RWY00_CODE.pdf'], lambda name, lines=lines: lines, 'https://example.org/invented', CYCLE)
            else:
                doc = proc_records.build_pdf_dir(icao, [page.name], lambda name, lines=lines: [lines], CYCLE)
            found |= {KIND[p['kind']] for p in doc['procedures'] if p['kind'] in KIND}
    return found


def unread(entries):
    """`id:kind` for every kind that an entry with a reader declares and its invented pages do not give."""
    return sorted(f'{e["id"]}:{kind}' for e in entries if e.get('reader') is not None and e.get('kinds') for kind in set(e['kinds']) - kinds_read(e))


@case('K1280', 'A State said done reads its procedures on its invented pages through detection: every declared kind of every entry of the register, and the case sees a page that another layout takes', 'K', static=True,
      tags=('procedure-readers', 'source-atlas'), rule='SPEC § 5 octies, « Done »: a State that the progress says done reads at least one procedure of each kind it reads, on an invented page, the way the suite reads it')
def kd1(c):
    _tools()
    import proc_layouts as L
    import proc_readers as R
    c.eq(unread(R.READERS), [], 'every declared kind gives a procedure through detection', what='register')
    lines = json.loads((ROOT / 'frame' / 'aerodb' / 'reader_progress.json').read_text(encoding='utf-8'))['procedures']['states']
    done = {zone: line for zone, line in lines.items() if line['state'] == 'up-to-date'}
    c.ge(len(done), 1, 'the layer says at least one State done', what='done')
    for zone, line in sorted(done.items()):
        proved = set().union(*(kinds_read(e) for e in R.READERS if e.get('reader') is not None and zone in e.get('zones', ())))
        c.eq(sorted(set(line['read']) - proved), [], 'each kind that the State is said to read comes out of an invented page', what=zone)

    # counter-proof (1): a layout placed first takes EVERY page and reads nothing: every entry that reads pages is named
    greedy = L.BY_NAME['de-route']._replace(name='zz-takes-all', detect=lambda rows: True, read=None)
    paged = sorted(f'{e["id"]}:{kind}' for e in R.READERS if e.get('reader') is not None and e.get('layouts') for kind in e.get('kinds', ()))
    with patch.object(L, 'LAYOUTS', [greedy, *L.LAYOUTS]):
        c.eq(unread(R.READERS), paged, 'a register entry that does not take its page is seen', what='every page taken')
    # counter-proof (2): the case that happened: a second layout of the same detection placed before the registered one takes ONE State, and only that one is named
    twin = L.BY_NAME['serial-inline']._replace(name='zz-twin', read=None)
    with patch.object(L, 'LAYOUTS', [twin, *L.LAYOUTS]):
        c.eq(unread(R.READERS), ['ead-hr:STAR'], 'the State whose page is taken is named, the others stay', what='one page taken')
