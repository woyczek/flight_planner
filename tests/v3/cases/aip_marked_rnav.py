"""K810–K819: marked RNAV PDF tables, invented data and explicit expectations."""
from lib import case
from cases import aip_marked_fixtures as f
from cases.aip_pdf_fixtures import changed, refuses, word


@case('K810', 'Marked RNAV: own track pair, distance and three explicit flows', 'K', static=True, tags=('airways-readers',), rule='Printed direction columns supply permission; consecutive checked coordinates supply geometry')
def k810(c):
    """Expect two points, one 1 NM leg and its F, B or FB source permission."""
    for flow in ('F', 'B', 'FB'):
        got = f.read(evidence=f.native(flow)); leg = got['segments'][0]
        c.eq((len(got['points']), len(got['segments'])), (2, 1), what='objects')
        c.eq([leg[k] for k in ('nm', 'trk', 'magTracks', 'lower', 'upper', 'dir')], [1.0, 0, [0, 180], 10000, 20000, flow], what='leg')
        c.eq(leg['levelDirections'], {k: ['odd' if k == 'F' else 'even'] for k in flow}, what='cruising series')
        c.eq((got['stats']['direction_read'], got['stats']['direction_unknown']), (1, 0), what='directions')


@case('K811', 'Marked RNAV: absence, wrong coordinates and unknown font glyphs leave direction unread', 'K', static=True, tags=('airways-readers',), rule='Never assume reciprocal permission for an unread native cell')
def k811(c):
    """Expect one unknown direction for each missing or unsupported native record."""
    wrong = f.native(); wrong[0]['words'][3]['text'] = '460000N'
    bad_font = f.native(); bad_font[0]['words'][-1].update(text='\uf0ad', font='Unrelated')
    duplicate = f.native(); duplicate[0]['words'].append(word('Odd', 300, 105))
    for native in (None, [], [{'page': 1}], wrong, bad_font, duplicate):
        got = f.read(evidence=native)
        c.eq((got['segments'][0]['dir'], got['stats']['direction_unknown']), (None, 1), what='unknown direction')
    settings = f.profile(); settings['layout'].update(directionFont='ModelSymbol', downGlyph=[61441], upGlyph=[61442])
    native = f.native(); native[0]['words'][-2]['text'] = '\uf001'; native[0]['words'][-1]['text'] = '\uf002'
    c.eq(f.read(evidence=native, settings=settings)['segments'][0]['dir'], 'FB', what='profile-declared font glyphs')


@case('K812', 'Marked RNAV: no shortcut across unread events, wrong distances or missing route tracks', 'K', static=True, tags=('airways-readers',), rule='A VOR reference bearing is not the track of an airway leg')
def k812(c):
    """Expect no leg when either endpoint or its own track/distance is unreadable."""
    text = f.marked()
    for damaged in (text.replace('1.0\nFL', '12.0\nFL'), text.replace('45 01', '95 01'), text.replace('(RNAV) 000 / 180', 'R-120 MODEL VOR'), text.replace('# FGHIJ', '# KLMNO\nunread coordinates\n# FGHIJ'), text.replace('000 / 180', '361 / 180')):
        c.eq(f.read(texts=[damaged])['segments'], [], what='no false leg')


@case('K813', 'Marked RNAV: decimal spaced DMS, beacon identifiers and source-level limits', 'K', static=True, tags=('airways-readers',), rule='Read only printed identities, coordinates and limits; no replacement by nearby labels')
def k813(c):
    """Expect a decoded beacon, precise coordinates and nullable ambiguous limits."""
    text = f.marked().replace('# ABCDE', '# MODEL NDB (ZZ)').replace('00.00N', '00.25N')
    got = f.read(texts=[text]); first = got['segments'][0]['a']
    c.eq((first['id'], first['lat'], first['lon']), ('ZZ', 45.000069, 10.0), what='beacon coordinate')
    leg = f.read(texts=[f.marked().replace('FL100', 'H2410000 FT AMSL')])['segments'][0]
    c.eq((leg['lower'], leg['upper']), (10000, 20000), what='concatenated H24 and limit')
    leg = f.read(texts=[f.marked().replace('FL100', 'FL100\nFL150')])['segments'][0]
    c.eq((leg['lower'], leg['upper']), (None, None), what='ambiguous limits')


@case('K814', 'Marked RNAV: a conflicting point removes every incident leg across routes', 'K', static=True, tags=('airways-readers',), rule='A point with two positions is dropped, never one position chosen')
def k814(c):
    """Expect no retained edge and only the unconflicted endpoint."""
    second = f.marked(route='Z811').replace('45 00', '45 02')
    got = f.read(texts=[f.marked(), second])
    c.eq((len(got['segments']), got['stats']['conflicting_points']), (0, 1), what='conflict')
    c.eq([p['id'] for p in got['points']], ['FGHIJ'], what='point removed globally')


@case('K815', 'Marked RNAV: country, publisher and footer route are checked from content', 'K', static=True, tags=('airways-readers',), rule='Ownership never follows the deposited filename')
def k815(c):
    """Expect not-enr for each wrong owner or mismatched printed route."""
    for text in (f.marked().replace('XLAND', 'OTHERLAND'), f.marked().replace('MODEL AIS', 'OTHER AIS'), f.marked().replace('ENR 3.2 - Z810', 'ENR 3.2 - Z811'), f.marked().replace('ENR 3.2 - Z810 - 1', 'unread footer')):
        refuses(c, 'not-enr', lambda: f.read(texts=[text]))


@case('K816', 'Marked RNAV: every page needs one readable date and amendment; far future refused', 'K', static=True, tags=('airways-readers',), rule='Closed amendment refusal and common maximum of 56 days ahead')
def k816(c):
    """Expect no-amendment for missing, ambiguous, impossible or future dates."""
    for text in (f.marked(amdt='unknown'), f.marked(day='31 FEB 2026'), f.marked() + '\nAMDT 006', f.marked() + '\n13 NOV 2026'):
        refuses(c, 'no-amendment', lambda: f.read(texts=[text]))
    refuses(c, 'no-amendment', lambda: f.converted(texts=[f.marked(day='12 NOV 2029')]))
    second = f.marked(route='Z811').replace('AMDT 005', '')
    refuses(c, 'no-amendment', lambda: f.read(texts=[f.marked(), second]))


@case('K817', 'Marked RNAV: only contiguous same-route printed page continuations are joined', 'K', static=True, tags=('airways-readers',), rule='No guessed join across a missing, repeated or different route page')
def k817(c):
    """Expect one cross-page leg; reject a gap, repetition or foreign continuation."""
    body = f.marked().split('# FGHIJ')[0].split('Z810\n', 1)[1]
    first = f.marked(body=body)
    last = f.marked(body='# FGHIJ\n45 01 00.00N 010 00 00.00E', sequence=2)
    got = f.read(texts=[first, last]); leg = got['segments'][0]
    c.eq((leg['page'], leg['_endPage'], got['stats']['direction_unknown']), (1, 2, 1), what='continuation')
    for pages in ([first, last.replace('Z810 - 2', 'Z810 - 3')], [first, last.replace('Z810 - 2', 'Z811 - 2')], [f.marked(), f.marked()]):
        refuses(c, 'not-enr', lambda: f.read(texts=pages))


@case('K818', 'Marked RNAV: input, page count, coordinate bounds and marker vocabulary are bounded', 'K', static=True, tags=('airways-readers',), rule='A reader refuses bad values rather than raising an unrelated exception')
def k818(c):
    """Expect exact closed reasons and discard overlong track lines."""
    refuses(c, 'not-enr', lambda: f.read(texts=[]))
    refuses(c, 'too-many-pages', lambda: f.read(texts=[f.marked()] * 201))
    refuses(c, 'not-routes', lambda: f.read(texts=[f.marked().replace('ENR 3.2', 'ENR 3.1')]))
    for field, value in [('bounds', [0, 1]), ('pointMarkers', ['#']), ('trackPrefix', 8)]:
        settings = f.profile(); settings['layout'][field] = value
        refuses(c, 'bad-values', lambda: f.read(settings=settings))
    c.eq(f.read(texts=[f.marked().replace('(RNAV) 000 / 180', 'x' * 401 + '(RNAV) 000 / 180')])['segments'], [], what='long line discarded')


@case('K819', 'Marked RNAV: another State changes profile values only; common derivative preserves direction', 'K', static=True, tags=('airways-readers',), rule='Family reuse without source-id branches and shared conversion only')
def k819(c):
    """Expect one leg under another profile and exact dated finite GeoJSON facts."""
    settings = f.profile(); settings.update(country='YLAND', publisher='Other AIS'); settings['layout'].update(pointMarkers=[ord('@')], trackPrefix='(RNP)')
    text = f.marked().replace('XLAND', 'YLAND').replace('MODEL AIS', 'OTHER AIS').replace('#', '@').replace('(RNAV)', '(RNP)')
    c.eq(len(f.read(texts=[text], settings=settings)['segments']), 1, what='profile-only State')
    packet = f.converted(evidence=f.native('B')); leg = packet[0]['features'][-1]['properties']
    c.eq((packet[1], packet[2], packet[0]['issue'], leg['dir'], leg['levelDirections']), (2, 1, '2026-11-12', 'B', {'B': ['even']}), what='common derivative')
