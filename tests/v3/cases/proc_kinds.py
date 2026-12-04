"""Area K - the KINDS of procedures that each reader of the register is PROVED to read (SOG-0754, the layer « Procédures », lot G1, 1 Dec 2026).

« La preuve est un CAS du dépôt, sorte par sorte, sur des données FABRIQUÉES. Jamais une mesure sur ses fichiers ou sur son poste. Une sorte sans cas n'est pas lue. » (the ergonomist, through the relay): the register `tools/proc_readers.py` says, for each reader with a reader, the kinds (`SID`, `STAR`, `IAC`: the approaches) that it reads — and this case READS the invented pages of the repository through each reader and compares: a kind that no page proves is not declared, a kind that a reader produces and the register does not say is red.

Rules covered
  * K1357 Italy: the three approach forms with their coordinate appendix are branched (detection, positions from the appendix only, a refused page, the register).
  * K797 the register and its proofs: the closed list of kinds, every entry says exactly the kinds that the invented pages of its reader give (the State pages of `tests/v3/fixtures/procedure_readers/`, and the public-domain subset of the CIFP of the FAA), the readers that no page proves (Georgia, the table ICAO) say none, the charts of the French overseas aerodromes (FM, TF, NT, NW) are read by the SIA reader as France, `kinds_of(zone)` is the union for a State, and the register refuses a kind outside the list or claimed by an entry with no reader.
"""
import sys
from pathlib import Path

from lib import ROOT, case

FIXTURES = ROOT / 'tests' / 'v3' / 'fixtures' / 'procedure_readers'
KIND = {'SID': 'SID', 'STAR': 'STAR', 'APP': 'IAC'}      # what the readers call a kind -> the closed list of the register (the approaches are « APP » in the pages, IAC in the files)


def _tools():
    tools = str(ROOT / 'tools')
    if tools not in sys.path:
        sys.path.insert(0, tools)


def _rows(name):
    return (FIXTURES / name).read_text(encoding='utf-8').split('\n')


def _layout(layout, files, **kw):
    """The kinds that a layout of `proc_layouts` reads on invented pages (a kind outside the three — « MIXED » — is not one)."""
    import proc_layouts as L
    found = set()
    for f in files:
        r = L.read_page(layout, _rows(f), **kw)
        if r.get('warnings'):
            continue      # a kind counts only from a page read with NO warning (the page that warns proves nothing)
        found |= {KIND[t.get('kind', r.get('kind'))] for t in r.get('tables', []) if t.get('kind', r.get('kind')) in KIND}      # a table says its kind, or (uk-app) the page does
    return found


def _serial_inline():
    """The kinds of the inline serial tables, read the way the launcher reads them: through the coordinator, from the invented cells and coordinates; a procedure to check proves nothing."""
    from cases.proc_serial_inline import build
    return {KIND[p['kind']] for p in build()['procedures'] if p['status'] == 'check'}


def proofs():
    """{ id of an entry of the register: the kinds that the invented pages of its reader prove }; an entry that is not here has no page that proves anything."""
    _tools()
    import proc_cifp as C
    import proc_sia as S
    docs, _ = C.parse(l.rstrip('\r\n') for l in open(ROOT / 'frame' / 'aerodb' / 'test' / 'fixtures' / 'cifp' / 'KSEA_subset.arinc', encoding='latin-1'))
    ie = sorted(str(p.relative_to(FIXTURES)).replace('\\', '/') for p in (FIXTURES / 'ie').rglob('*.rows.txt'))
    sia = {f: S.parse_code_table(_rows(f)) for f in ('fr/AD_2_LFZA_DATA_RWY27_ILS_Z_CODE.pdf.rows.txt', 'fr/AD_2_LFZE_DATA_RWY26_INA_RNAV_ILS_Z_CODE.pdf.rows.txt', 'fr/national/LFZR-layout.rows.txt', 'fr/national/LFZU-STAR-CODE.rows.txt')}
    return {
        'sia-eaip': {KIND[r['kind']] for r in sia.values() if r['groups'] and not r['warnings']},
        'faa-cifp': {KIND[p['id'].split('.')[1]] for p in docs['KSEA']['procedures']},
        'ead-es': _layout('es-prose', ['es/es_gcza.rows.txt']),
        'ead-it': _layout('it-app', ['it/it_liza.rows.txt', 'it/it_lizb.rows.txt']),
        'ead-uk': _layout('uk-coding', ['uk/uk_sid.rows.txt', 'uk/uk_star.rows.txt']) | _layout('uk-app', ['uk/uk_app_coding.rows.txt']),
        'ead-at': _layout('at-coding', ['at/at_star.rows.txt']),
        'ead-be': _layout('be-coding', ['be/be_iac.rows.txt']),
        'ead-am': _layout('am-coding', ['am/am_star.rows.txt']),
        'ead-de': _layout('de-route', ['de/de_star.rows.txt']),
        'ead-hr': _serial_inline(),
        'ead-ie': _layout('ei-coding', ie),
        'lfv-local': _layout('se-coding', ['se/ESZY-GAFOV-3M.rows.txt', 'se/ESZY-XUTIV-5L.rows.txt'], kind_hint=None),
    }


@case('K797', 'Procedure readers, SOG-0754 lot G1: the register `tools/proc_readers.py` says for each reader the KINDS of procedures (SID, STAR, IAC: the approaches) that it reads, and each is PROVED by a case on invented pages — the entries that no page proves say none, `kinds_of(zone)` is the union for a State, and the register refuses a kind outside the closed list or claimed by an entry with no reader',
      'K', static=True, tags=('source-atlas',),
      rule='SOG-0754 (the ergonomist, 1 Dec 2026): « la preuve est un CAS du dépôt, sorte par sorte, sur des données FABRIQUÉES ; une sorte sans cas n\'est pas lue ; icao-tab ne vaut pour un État que si le registre l\'y rattache » — the invented pages of tests/v3/fixtures/procedure_readers/ and the public-domain subset of the FAA CIFP')
def k797(c):
    _tools()
    import proc_readers as R
    c.eq(R.KINDS, ('SID', 'STAR', 'IAC'), 'the closed list of kinds', what='closed list')
    proven = proofs()
    declared = {e['id']: set(e.get('kinds', ())) for e in R.READERS}
    c.eq({i: sorted(k) for i, k in declared.items() if k}, {i: sorted(k) for i, k in proven.items() if k}, 'every kind that the register says a reader reads is the kind that the invented pages of that reader give — and every kind that they give is said (a kind with no case is not read, a kind that a case proves and the register does not say is red)', what='proved')
    c.eq(sorted(i for i, k in declared.items() if not k), sorted(['ead-ge', 'ead-icao-tab', 'aip-ground', 'none-naviair', 'none-navcan', 'none-lfv']),
         'the readers that no invented page proves say NONE (Georgia, the table ICAO, the ground names, and the States with no reader): to give them a kind, a page is invented and a case proves it', what='unproved')
    c.eq({z: R.kinds_of(z) for z in ('us', 'fr', 'gb', 'es', 'it', 'ie', 'at', 'be', 'de', 'am', 'ge', 'dk', 'se', 'xx')}, {'us': ('SID', 'STAR', 'IAC'), 'fr': ('SID', 'STAR', 'IAC'), 'gb': ('SID', 'STAR', 'IAC'), 'es': ('SID',), 'it': ('IAC',), 'ie': ('SID', 'STAR'), 'at': ('STAR',), 'be': ('IAC',), 'de': ('STAR',), 'am': ('STAR',), 'ge': (), 'dk': (), 'se': (), 'xx': ()},
         'the kinds of a State: the union of the kinds of the entries with a reader that name its zone; the table ICAO (no zone) and the local Swedish archive (no zone) prove nothing for a State; a State with no entry has none', what='by State')
    import proc_fr_iac as F
    overseas = {code: F.read_profile(_rows('fr/national/' + code + '-IAC.rows.txt'), code, f'AD_2_{code}_IAC_RWY{rw}_ILS_{v}_LOC_{v}.pdf', '2026-11-26') for code, rw, v in (('FMZK', '14', 'Z'), ('TFXC', '12', 'Y'), ('NTXA', '04', 'Y'), ('NWXB', '11', 'Y'))}
    c.eq(({code: p is not None for code, p in overseas.items()}, R.kinds_of('fr'), [z for z in ('fm', 'tf', 'so', 'nl') if R.kinds_of(z)]),
         ({'FMZK': True, 'TFXC': True, 'NTXA': True, 'NWXB': True}, ('SID', 'STAR', 'IAC'), []),
         'the SIA reader reads the charts of the French overseas aerodromes (FM Réunion and Mayotte, TF Antilles and Guyane, NT French Polynesia, NW New Caledonia: invented pages) as approaches of FRANCE: the register attaches them to the zone `fr` and to no other — `fm` (Micronesia), `tf` (the TAAF), `so` (Somalia) and `nl` (the Netherlands) are other States, with no reader of the SIA', what='overseas')
    c.eq(R.register_problems(), [], 'the register has no problem', what='register')
    bad = [dict(R.READERS[0], kinds=('SID', 'XYZ')), dict(R.READERS[1], kinds=('SID', 'SID')), dict(R.READERS[2], kinds='SID'), dict(next(e for e in R.READERS if e['reader'] is None), kinds=('SID',))]
    c.eq(R.register_problems(bad), sorted(['kinds-not-closed:' + bad[0]['id'], 'kinds-not-closed:' + bad[1]['id'], 'kinds-not-closed:' + bad[2]['id'], 'kinds-without-reader:' + bad[3]['id']]), 'a kind outside the closed list, a kind said twice, kinds that are not a list, and kinds claimed by an entry with no reader are refused', what='refused')


FORMS = {'it/it_named_rnp_annex.rows.txt': ('named-rnp-annex', 2), 'it/it_ils_segments_annex.rows.txt': ('ils-segments-annex', 4), 'it/it_rnp_metric.rows.txt': ('rnp-metric', 2)}


@case('K1357', 'Italy, the three approach forms with their coordinate appendix, BRANCHED: through detection each gives an approach to check whose points are placed by an appendix that prints WGS84 only, never by the free list; a contradiction of datum refuses the page', 'K', static=True,
      tags=('procedure-readers', 'source-atlas'), rule='SPEC § 5 octies, « Branched: the Italian approach forms »; the invented pages of the author, copied in tests/v3/fixtures/procedure_readers/it/')
def kb1(c):
    _tools()
    import proc_readers as R
    import proc_records as P
    free = ['%s 43 00 00.0N 005 00 00.0E' % name for name in ('ZENAA', 'ZENAB', 'ZENAC', 'ZENAD')]      # another document of the aerodrome that prints a list of coordinates, with no datum
    c.eq(len(P.waypoint_coords(free)), 4, 'the witness: the free list would place the four points', what='free list')
    for file, (layout, points) in FORMS.items():
        rows = _rows(file)

        def build(page):
            doc = P.build_pdf_dir('LIZZ', ['a.pdf', 'list.pdf'], lambda name: [page if name == 'a.pdf' else free], '2026-11-26')
            return doc['procedures'], [(f['layout'], f['ok'], f.get('reason')) for f in doc['formats'] if f['file'] == 'a.pdf']
        records, pages = build(rows)
        c.eq((pages, [(r['kind'], r['status'], len(r['points'])) for r in records]), ([(layout, True, None)], [('APP', 'check', points)]), 'detection takes the page and gives an approach to check', what=layout)
        c.ok(all(p['lat'] is not None and p.get('coords_from') is None for p in records[0]['points']) and bool(records[0]['partial']['unread']), str(records[0]['points']),
             'every point from the appendix of the page; what is not interpreted stays said on the record', what=layout + ' positions')
        records, pages = build([row.replace('Coordinates (WGS84)', 'Coordinates') for row in rows])
        c.eq(([(p['lat'], p.get('coords_from')) for p in records[0]['points']], records[0]['status'], records[0].get('doubt')), ([(None, None)] * points, 'doubt', 'unresolved'),
             'the datum words removed: no position, from the appendix or from the list, and the record says it', what=layout + ' no datum')
        c.eq(build(['Datum ED50', *rows]), ([], [(layout, False, 'refused')]), 'two datums that contradict: the page is refused', what=layout + ' two datums')
    entry = next(e for e in R.READERS if e['id'] == 'ead-it')
    c.eq((entry['layouts'], R.kinds_of('it')), (('it-app', *[layout for layout, _ in FORMS.values()]), ('IAC',)), 'the register of Italy names them; the kinds of the State do not change', what='register')
