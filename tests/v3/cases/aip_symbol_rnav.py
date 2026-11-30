"""K804–K806: symbolic-coordinate RNAV tables, all inputs invented."""
from lib import case
from cases import aip_pdf_fixtures as f


@case('K804', 'Symbol RNAV: directional minimum FL and odd/even series come from matching arrows', 'K', static=True, tags=('airways-readers',), rule='A numeric minimum is evidence only beside the correct printed directional arrow')
def k804(c):
    """Expect 11000/12000 ft direction floors and no assumption without evidence."""
    for flow in ('F', 'B', 'FB'):
        got = f.read('symbol_rnav', evidence=f.native('symbol_rnav', flow))
        c.eq((len(got['points']), len(got['segments'])), (2, 1), what='geometry')
        leg = got['segments'][0]
        c.eq(leg['dir'], flow, what='flow')
        c.eq(leg['directionFloors'], {k: 11000 if k == 'F' else 12000 for k in flow}, what='directional floors')
        c.eq(leg['levelDirections'], {k: ['odd' if k == 'F' else 'even'] for k in flow}, what='directional series')
    c.eq(f.read('symbol_rnav')['stats']['direction_unknown'], 1, what='native absent')
    evidence = f.native('symbol_rnav'); evidence[0]['words'][-2]['text'] = '↓'
    c.eq(f.read('symbol_rnav', evidence=evidence)['stats']['direction_unknown'], 1, what='arrow disagrees with column')
    evidence = f.native('symbol_rnav'); evidence[0]['words'].append(f.word('Unread', 300, 250))
    c.eq(f.read('symbol_rnav', evidence=evidence)['stats']['direction_unknown'], 1, what='partially read minimum cell')


@case('K805', 'Symbol RNAV: adjacent same-route page continuation and declared numeric inheritance only', 'K', static=True, tags=('airways-readers',), rule='A continuation is never invented across another route or a missing page')
def k805(c):
    """Expect one cross-page leg; a sequence gap produces no leg."""
    readers, _ = f.modules(); reader = readers.load('symbol_rnav'); settings = f.profile('symbol_rnav')
    text = f.page('symbol_rnav'); before, after = text.split('▲ FGHIJ')
    tail = f.page('symbol_rnav', body='1 2 3 4 5 6\n▲ FGHIJ' + after, sequence=2)
    got = reader.read([before, tail], settings)
    c.eq((len(got['segments']), got['segments'][0]['_endPage'], got['stats']['direction_unknown']), (1, 2, 1), what='continuation')
    crossing = f.changed(settings); crossing['layout'].update(crossPage=True, continuation=[132, 30, 25])
    first = f.native('symbol_rnav')[0]; second = f.changed(first); second['page'] = 2
    second['words'] = second['words'][:2] + second['words'][5:8]
    first['words'] = first['words'][:5] + first['words'][8:]
    got = reader.read([before, tail], crossing, native=[first, second])
    c.eq((got['segments'][0]['dir'], got['stats']['direction_unknown']), ('FB', 0), what='coordinate-matched cross-page direction')
    c.eq(reader.read([before, tail.replace('Z801 - 2', 'Z801 - 3')], settings)['segments'], [], what='sequence gap')
    c.eq(reader.read([before, tail.replace('Z801 - 2', 'Z802 - 2')], settings)['segments'], [], what='other route')
    inherited = f.changed(settings); inherited['layout']['inheritLimits'] = True
    f.refuses(c, 'not-enr', lambda: reader.read([text], inherited))
    note = 'When data are missing the last\nreported values are valid till the next entry.'
    c.eq(len(reader.read([text + '\n' + note], inherited)['segments']), 1, what='explicit inheritance rule')
    extension = "\n000/180\n1.0\n▲ KLMNO\n45°02'00''N 010°00'00''E"
    got = reader.read([text + extension + '\n' + note], inherited)
    c.eq([(s['lower'], s['upper']) for s in got['segments']], [(10000, 20000), (10000, 20000)], what='declared limits inherited')
    got = reader.read([text + extension], settings)
    c.eq((got['segments'][1]['lower'], got['segments'][1]['upper']), (None, None), what='no implicit inheritance')


@case('K806', 'Symbol RNAV: broken markers, ownership and impossible coordinates refuse or break the chain', 'K', static=True, tags=('airways-readers',), rule='Refuse by printed content, keep every unread reporting event as a barrier')
def k806(c):
    """Expect no shortcut past an unread point and exact closed refusal reasons."""
    text = f.page('symbol_rnav')
    for damaged in (text.replace('1.0', '15.0'), text.replace("45°01'00''N", "95°01'00''N"), text.replace('▲ FGHIJ', '▲ UNREAD POINT\nnot coordinates\n▲ FGHIJ')):
        c.eq(f.read('symbol_rnav', damaged)['segments'], [], what='broken chain')
    f.refuses(c, 'not-enr', lambda: f.read('symbol_rnav', text.replace('Model AIS', 'Other AIS')))
    f.refuses(c, 'no-amendment', lambda: f.read('symbol_rnav', text.replace('(A05/26)', '(unknown)')))
    settings = f.profile('symbol_rnav'); settings['layout']['consistentAmendmentYear'] = True
    f.refuses(c, 'no-amendment', lambda: f.read('symbol_rnav', text.replace('(A05/26)', '(A05/25)'), settings=settings))
