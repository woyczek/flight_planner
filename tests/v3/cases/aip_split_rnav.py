"""K820–K829: split RNAV PDF tables, invented data and explicit expectations."""
import json
import time
from lib import ROOT, case
from cases import aip_marked_fixtures as f
from cases.aip_pdf_fixtures import changed, refuses, word


@case('K820', 'Split RNAV: compact DMS rows, own track/reverse/distance and three printed flows', 'K', static=True, tags=('airways-readers',), rule='Own checked track/distance and direction read from native columns')
def k820(c):
    """Expect two points, one 1 NM leg and explicit F/B/FB cruising permission."""
    for flow in ('F', 'B', 'FB'):
        got = f.read('split_rnav', evidence=f.native(flow)); leg = got['segments'][0]
        c.eq((len(got['points']), len(got['segments'])), (2, 1), what='geometry')
        c.eq([leg[k] for k in ('nm', 'trk', 'magTracks', 'dir')], [1.0, 0, [0, 180], flow], what='leg')
        c.eq(got['stats']['direction_unknown'], 0, what='directions')


@case('K821', 'Split RNAV: missing, empty, damaged and ambiguous native evidence is never reciprocal', 'K', static=True, tags=('airways-readers',), rule='Unknown direction remains unknown for the mandatory common-writer refusal')
def k821(c):
    """Expect one unknown direction for each unsupported evidence set."""
    repeated = f.native(); repeated.append(changed(repeated[0]))
    wrong = f.native(); wrong[0]['words'][3]['text'] = '460000N'
    nonfinite = f.native(); nonfinite[0]['words'][0]['x0'] = float('inf')
    for evidence in (None, [], f.native(''), repeated, wrong, nonfinite):
        got = f.read('split_rnav', evidence=evidence)
        c.eq((got['segments'][0]['dir'], got['stats']['direction_unknown']), (None, 1), what='unread direction')


@case('K822', 'Split RNAV: VOR reference bearings, route totals and wrong distances are not own legs', 'K', static=True, tags=('airways-readers',), rule='Two own track cells followed by their distance, checked against endpoints')
def k822(c):
    """Expect no leg from incomplete track rows or a misleading reference distance."""
    text = f.split()
    for damaged in (text.replace('000°\n180°\n1.0 NM', 'R-120 MODEL VOR\n1.0 NM'), text.replace('000°\n180°', '000°'), text.replace('180°\n1.0 NM', '180°\n20.0 NM'), text.replace('000°', '361°'), text.replace('1.0 NM\nFL200', 'Route total length: 1.0 NM\nFL200')):
        c.eq(f.read('split_rnav', [damaged])['segments'], [], what='no false leg')
    c.eq(f.read('split_rnav', [text.replace('180°', '-')])['segments'][0]['magTracks'], [0], what='printed unavailable reverse')


@case('K823', 'Split RNAV: unread coordinate events, out-of-bounds DMS and extra points break the chain', 'K', static=True, tags=('airways-readers',), rule='Every marked reporting event is a barrier, even when its coordinates are unread')
def k823(c):
    """Expect no shortcut around any damaged reporting point."""
    text = f.split()
    for damaged in (text.replace('450100N', '950100N'), text.replace('450100N', '456100N'), text.replace('# FGHIJ', '# KLMNO\nunread coordinates\n# FGHIJ'), text.replace('0100000E\n000°', 'unread longitude\n000°')):
        c.eq(f.read('split_rnav', [damaged])['segments'], [], what='barrier')
    damaged = text.replace('000°', 'x' * 401 + '000°')
    c.eq(f.read('split_rnav', [damaged])['segments'], [], what='long track line discarded')


@case('K824', 'Split RNAV: page continuations, metadata-only backs and unknown body pages', 'K', static=True, tags=('airways-readers',), rule='Only printed consecutive pages may continue; unread body pages interrupt the chain')
def k824(c):
    """Expect one cross-page leg, but none across a page containing unread body text."""
    head = f.split().split('# FGHIJ')[0]
    tail = f.split(body='# FGHIJ\n450100N\n0100000E', sequence=2)
    got = f.read('split_rnav', [head, tail])
    c.eq((len(got['segments']), got['segments'][0]['_endPage']), (1, 2), what='continuation')
    blank = f.split(body='', sequence=2)
    got = f.read('split_rnav', [f.split(), blank])
    c.eq((len(got['segments']), got['stats']['metadata_only_pages']), (1, 1), what='metadata-only page')
    opaque = f.split(body='UNREAD BODY\nUNKNOWN ROUTE DATA\nMORE BODY\nUNKNOWN TABLE', sequence=2)
    got = f.read('split_rnav', [head, opaque, tail.replace('Z810 - 2', 'Z810 - 3')])
    c.eq((len(got['segments']), got['stats']['unread_pages']), (0, 1), what='unknown page barrier')
    settings = f.profile('split_rnav'); settings['layout'].update(tableHeader='1 2 3 4 5 6', crossPage=True, continuation=[132, 30, 45])
    first = f.split(body='Z810 Route total length: 1.0 NM\n# ABCDE\n450000N\n0100000E\n000° 180° FL200 FL100')
    last = f.split(body='1 2 3 4 5 6\n1.0 NM\nClass C\n# FGHIJ\n450100N\n0100000E', sequence=2)
    native = f.native(); second = changed(native[0]); second['page'] = 2
    second['words'] = second['words'][:2] + second['words'][5:8]
    native[0]['words'] = native[0]['words'][:5] + native[0]['words'][8:]; native.append(second)
    got = f.read('split_rnav', [first, last], evidence=native, settings=settings)
    c.eq((got['segments'][0]['nm'], got['segments'][0]['dir'], got['stats']['direction_unknown']), (1.0, 'FB', 0), what='source field split by page break')
    for damaged in (last.replace('1.0 NM', '1.0 NM\n2.0 NM'), last.replace('1.0 NM', 'unread distance'), last.replace('1 2 3 4 5 6', 'Unknown header')):
        c.eq(f.read('split_rnav', [first, damaged], settings=settings)['segments'], [], what='ambiguous continuation distance')


@case('K825', 'Split RNAV: conflicting positions remove a point and every incident leg', 'K', static=True, tags=('airways-readers',), rule='Never retain one of two incompatible source positions')
def k825(c):
    """Expect only the unconflicted middle point and no edge."""
    text = f.split() + '\n000°\n180°\n1.0 NM\nFL200\nFL100\n# ABCDE\n450200N\n0100000E'
    got = f.read('split_rnav', [text])
    c.eq((len(got['segments']), got['stats']['conflicting_points']), (0, 1), what='conflict')
    c.eq([p['id'] for p in got['points']], ['FGHIJ'], what='point removed globally')


@case('K826', 'Split RNAV: ownership, route declaration, part and sequential headings checked by content', 'K', static=True, tags=('airways-readers',), rule='No identity, section or route guessed from a filename')
def k826(c):
    """Expect closed refusals for every mismatched State, route or heading."""
    text = f.split()
    for damaged in (text.replace('XLAND', 'OTHERLAND'), text.replace('MODEL AIS', 'OTHER AIS'), text.replace('Z810 Route total', 'Z811 Route total'), text.replace('Z810 - 1', 'Z810 - 2')):
        refuses(c, 'not-enr', lambda: f.read('split_rnav', [damaged]))
    refuses(c, 'not-routes', lambda: f.read('split_rnav', [text.replace('ENR 3.2', 'ENR 3.1')]))
    refuses(c, 'not-enr', lambda: f.read('split_rnav', [text, f.split(sequence=2, route='Z811')]))


@case('K827', 'Split RNAV: WEF and publisher amendment on every page; common future-date refusal', 'K', static=True, tags=('airways-readers',), rule='Latest printed date, never an assumed AIRAC or filename date')
def k827(c):
    """Expect exact no-amendment refusals and the newest date across owned pages."""
    for text in (f.split(day='31 FEB 2026'), f.split(amdt='unknown'), f.split().replace('WEF 12 NOV 2026', ''), f.split().replace('MODEL AIS 005/2026', 'MODEL AIS 005/2026 006/2026')):
        refuses(c, 'no-amendment', lambda: f.read('split_rnav', [text]))
    refuses(c, 'no-amendment', lambda: f.converted('split_rnav', [f.split(day='12 NOV 2029')]))
    readers, _ = f.shared.modules()
    info = readers.load('split_rnav').identify([f.split(), f.split(body='', sequence=2, day='29 OCT 2026', amdt='004/2026')], f.profile('split_rnav'))
    c.eq(info['latest'], {'date': '2026-11-12', 'amdt': '005/2026'}, what='latest printed amendment')


@case('K828', 'Split RNAV: bounded input, numeric layout values and long normalised lines', 'K', static=True, tags=('airways-readers',), rule='Bounded reads and exact Refusal rather than arbitrary exceptions')
def k828(c):
    """Expect bounded refusals and a finite fast scan of oversized whitespace."""
    refuses(c, 'not-enr', lambda: f.read('split_rnav', []))
    refuses(c, 'too-many-pages', lambda: f.read('split_rnav', [f.split()] * 201))
    refuses(c, 'too-many-pages', lambda: f.read('split_rnav', ['x' * 200001]))
    for field, value in [('bounds', [50, 40, 0, 20]), ('pointMarkers', [-1]), ('atomicCollection', 'true'), ('tableHeader', 8)]:
        settings = f.profile('split_rnav'); settings['layout'][field] = value
        refuses(c, 'bad-values', lambda: f.read('split_rnav', settings=settings))
    start = time.monotonic(); got = f.read('split_rnav', [f.split() + '\n' + ' ' * 100000 + '\n' + 'x' * 50000])
    c.eq(len(got['segments']), 1, what='bounded line scan')
    c.ok(time.monotonic() - start < 1, 'scan duration', 'bounded whitespace and long lines must not cause regex backtracking')


@case('K829', 'Split RNAV: profile schema, State reuse, derivative facts and explicit collection requirement', 'K', static=True, tags=('airways-readers',), rule='A route document is a fragment; its derivative must not replace a whole State network')
def k829(c):
    """Expect reusable profile parameters and collection-required metadata in the common derivative."""
    settings = f.profile('split_rnav'); settings.update(country='YLAND', publisher='Other AIS'); settings['layout']['pointMarkers'] = [ord('@')]
    text = f.split().replace('XLAND', 'YLAND').replace('MODEL AIS', 'OTHER AIS').replace('#', '@')
    c.eq(len(f.read('split_rnav', [text], settings=settings)['segments']), 1, what='profile-only State')
    f.shared.modules()
    from aip import schema
    spec = json.loads((ROOT / 'frame/aerodb/sources/schema.json').read_text(encoding='utf-8'))
    c.eq(schema.errors(settings, spec), [], what='profile schema')
    packet = f.converted('split_rnav', evidence=f.native('FB'))
    c.eq((packet[1], packet[2], packet[0]['skipped']['requires_collection'], packet[0]['features'][-1]['properties']['dir']), (2, 1, 1, 'FB'), what='fragment derivative')
    json.dumps(packet[0], allow_nan=False)
