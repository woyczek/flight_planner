"""K800–K803: compact-coordinate RNAV tables, all inputs invented."""
import json
from lib import ROOT, case
from cases import aip_pdf_fixtures as f


@case('K800', 'Compact RNAV: own geometry, forward/backward/reciprocal published arrows and named series', 'K', static=True, tags=('airways-readers',), rule='Reader contract; direction is read from ruled columns, never the bearing')
def k800(c):
    """Expect two points, one leg, 1 NM, 000 degrees and the printed flow."""
    for flow in ('F', 'B', 'FB'):
        got = f.read(evidence=f.native(flow=flow))
        c.eq((len(got['points']), len(got['segments'])), (2, 1), what='objects')
        leg = got['segments'][0]
        c.eq([leg[k] for k in ('nm', 'trk', 'lower', 'upper', 'dir')], [1.0, 0, 10000, 20000, flow], what='leg')
        c.eq(leg['levelDirections'], {k: ['odd' if k == 'F' else 'even'] for k in flow}, what='series')
        c.eq((got['stats']['direction_read'], got['stats']['direction_unknown']), (1, 0), what='directions')
    got = f.read(text=f.page().replace('000°/180°', '000°'), evidence=f.native(flow='B'))
    c.eq(got['segments'][0]['dir'], 'B', 'a printed track alone grants no forward permission', what='single track')


@case('K801', 'Compact RNAV: missing, malformed, ambiguous or unsupported native cells stay unread', 'K', static=True, tags=('airways-readers',), rule='Missing directions never default to FB; writer must refuse unread-direction')
def k801(c):
    """Expect zero known directions for every corrupted native fixture."""
    variants = [None, [], [{'page': 1}], f.native()]
    variants[-1][0]['words'][3]['text'] = '460000N'
    duplicate = f.native(); duplicate[0]['words'].extend(f.changed(duplicate[0]['words'][2:5])); variants.append(duplicate)
    unknown = f.native(); unknown[0]['words'][-1]['text'] = '\uf123'; variants.append(unknown)
    nonfinite = f.native(); nonfinite[0]['width'] = float('nan'); variants.append(nonfinite)
    wrong_font = f.native(); wrong_font[0]['words'][-1].update(text='\uf0ad', font='Unrelated'); variants.append(wrong_font)
    remote_coords = f.native()
    for word in remote_coords[0]['words'][3:5]:
        word.update(x0=450, x1=490)
    variants.append(remote_coords)
    duplicate_header = f.native(); duplicate_header[0]['words'].append(f.word('Odd', 300, 110)); variants.append(duplicate_header)
    for evidence in variants:
        got = f.read(evidence=evidence)
        c.eq((got['stats']['direction_read'], got['stats']['direction_unknown'], got['segments'][0]['dir']), (0, 1, None), what='unread')
    settings = f.profile(); settings['layout']['pointWindow'] = 7
    c.eq(f.read(settings=settings, evidence=f.native())['stats']['direction_unknown'], 1, what='invalid column layout')


@case('K802', 'Compact RNAV: unknown points, inconsistent leg counts, conflicting positions and wrong distances never form shortcuts', 'K', static=True, tags=('airways-readers',), rule='Only consecutive valid points with their own printed distance; all incident conflicting identities removed')
def k802(c):
    """Expect no leg for each incomplete geometry and reject conflicting identities."""
    text = f.page()
    for damaged in (text.replace('1.0\nFL', '10.0\nFL'), text.replace('450100N', '950100N'), text.replace('Total DIST:', 'Unread total:'), text.replace('450100N 0100000E', 'unread coordinates')):
        c.eq(len(f.read(text=damaged)['segments']), 0, what='unjoined')
    body = 'Z802\n(RNAV 1)\nABCDE\n450200N 0100000E\nKLMNO\n450300N 0100000E\n000°/180°\n1.0\nFL200\nFL100\nTotal DIST:\n1.0 NM'
    readers, _ = f.modules()
    got = readers.load('compact_rnav').read([text, f.page(body=body, number=2)], f.profile())
    c.eq((len(got['segments']), got['stats']['conflicting_points']), (0, 1), what='conflict')
    c.eq(sorted(p['id'] for p in got['points']), ['FGHIJ', 'KLMNO'], what='conflicting point removed')


@case('K803', 'Compact RNAV: ownership, dates, bounds, schema and common conversion; another State changes only its profile', 'K', static=True, tags=('airways-readers',), rule='Published profile contract, closed refusals, no filename identity and no source-id dispatch')
def k803(c):
    """Expect explicit refusals, a schema-valid profile and a dated finite derivative."""
    readers, common = f.modules()
    from aip import schema, sets
    reader = readers.load('compact_rnav'); settings = f.profile(); text = f.page()
    for reason, damaged in [('not-enr', text.replace('XLAND', 'OTHERLAND')), ('no-amendment', text.replace('AIRAC AMDT 05/26', '')), ('not-routes', text.replace('ENR 3.2', 'ENR 3.1'))]:
        f.refuses(c, reason, lambda: reader.read([damaged], settings))
    f.refuses(c, 'too-many-pages', lambda: reader.identify([text] * 201, settings))
    bad = f.changed(settings); bad['layout']['bounds'] = [0, 1, 2]
    f.refuses(c, 'bad-values', lambda: reader.read([text], bad))
    f.refuses(c, 'no-amendment', lambda: common.convert(reader, settings, sets.Rule(settings), [text.replace('12 NOV 26', '12 NOV 29')], '2026-11-30'))
    alternate = f.changed(settings); alternate.update(id='otherais', zone='yy', country='YLAND', publisher='Another AIS')
    c.eq(len(reader.read([text.replace('XLAND', 'YLAND').replace('MODEL AIS', 'ANOTHER AIS')], alternate)['segments']), 1, what='profile-only State')
    spec = json.loads((ROOT / 'frame/aerodb/sources/schema.json').read_text(encoding='utf-8'))
    c.eq(schema.errors(settings, spec), [], what='schema')
    packet = common.convert(reader, settings, sets.Rule(settings), [text], '2026-11-30', native=f.native())
    c.eq((packet[1], packet[2], packet[0]['issue'], packet[0]['deposited']), (2, 1, '2026-11-12', '2026-11-30'), what='converted')
    c.eq(packet[0]['features'][-1]['properties']['dir'], 'FB', what='direction survives GeoJSON')
    c.eq(f.read(text=text.replace('000°/180°', 'x' * 401 + '000°/180°'))['segments'], [], what='long line discarded')
