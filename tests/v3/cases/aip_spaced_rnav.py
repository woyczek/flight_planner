"""K807–K809: spaced-coordinate RNAV tables, all inputs invented."""
from lib import case
from cases import aip_pdf_fixtures as f


@case('K807', 'Spaced RNAV: wrapped tracks, MEA/MOCA and forward/backward published cruising series', 'K', static=True, tags=('airways-readers',), rule='Independent geometry check and explicit direction columns')
def k807(c):
    """Expect own 1 NM leg, 11000/10000 ft minima and the printed flow."""
    for flow in ('F', 'B', 'FB'):
        got = f.read('spaced_rnav', evidence=f.native('spaced_rnav', flow)); leg = got['segments'][0]
        c.eq([leg[k] for k in ('nm', 'trk', 'mea', 'moca', 'dir')], [1.0, 0, 11000, 10000, flow], what='leg')
        c.eq(got['stats']['direction_unknown'], 0, what='directions')
    evidence = f.native('spaced_rnav'); evidence[0]['words'][-1]['text'] = 'EvenUnclear'
    c.eq(f.read('spaced_rnav', evidence=evidence)['stats']['direction_unknown'], 1, what='partially read cell is unknown')


@case('K808', 'Spaced RNAV: named directional level restrictions and unresolved notes stay explicit', 'K', static=True, tags=('airways-readers',), rule='Named source endpoints resolve the level restriction; no cardinal-bearing inference')
def k808(c):
    """Expect an exclusive forward ceiling and unknown directions for an unresolved note."""
    settings = f.profile('spaced_rnav'); settings['layout']['namedBandNotes'] = True
    text = f.page('spaced_rnav') + '\nFrom ABCDE to FGHIJ eastbound only available below FL195'
    got = f.read('spaced_rnav', text, f.native('spaced_rnav'), settings)
    c.eq(got['segments'][0]['directionBands'], {'F': {'upper': 19500, 'upperExclusive': True}}, what='restriction')
    got = f.read('spaced_rnav', text.replace('FGHIJ eastbound', 'KLMNO eastbound'), f.native('spaced_rnav'), settings)
    c.eq((got['segments'][0]['dir'], got['stats']['direction_unknown']), (None, 1), what='unresolved note')


@case('K809', 'Spaced RNAV: bounds, unread markers, own distance and every printed page amendment', 'K', static=True, tags=('airways-readers',), rule='No shortcuts, no silently accepted undated page and profile-only State parameters')
def k809(c):
    """Expect no leg across broken events, and refusal of a second undated page."""
    text = f.page('spaced_rnav')
    for damaged in (text.replace('1.0 NM', '20.0 NM'), text.replace('45 01 00 N', '95 01 00 N'), text.replace('C FGHIJ', 'R KLMNO\nunread coordinates\nC FGHIJ')):
        c.eq(f.read('spaced_rnav', damaged)['segments'], [], what='unjoined')
    readers, _ = f.modules(); reader = readers.load('spaced_rnav'); settings = f.profile('spaced_rnav')
    f.refuses(c, 'no-amendment', lambda: reader.read([text, f.page('spaced_rnav', number=2).replace('AMDT 005 2026', '')], settings))
    f.refuses(c, 'not-enr', lambda: reader.read([text, text], settings))
    c.eq(f.read('spaced_rnav')['stats']['direction_unknown'], 1, what='no native evidence')
