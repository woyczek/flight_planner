"""Area K - the reader of the AD 4 sheets of Bosnia and Herzegovina, traffic circuit written in prose (`tools/bhansa_ad.py`, SOG-0917).

Every page below is INVENTED on the same STRUCTURE as the real sheet (header with « AD 4 - n », section headings listed before their content, the numbered table rows
of the neighbouring sections in between, the amendment and the date at the foot of each page, a stray space inside a word); aerodrome, sentences and values are invented.

Rules covered
  * K1670 the recognition: the title printed in the pages (never a file name), the amendment of each page, `NEW EDITION`; the refusals of the closed list;
  * K1671 the vocabulary: side, floor of turns, height, in the unit PUBLISHED (nothing converted, nothing defaulted), the sentences as printed, a sentence run over a page break,
    cut where the text layer jumps to a table, no hand ever;
  * K1672 « never a silent cut »: a sentence the vocabulary cannot file sets `others`; two sentences that disagree give no fact; a sheet that says nothing is `none`, never an absence;
  * K1673 the bounds on hostile input: pages, a page of a million characters, a thousand sentences, control characters, a sentence with no end.
"""
import sys

from lib import ROOT, case


def _mod():
    tools = str(ROOT / 'tools')
    if tools not in sys.path:
        sys.path.insert(0, tools)
    import bhansa_ad
    return bhansa_ad


HEAD = 'LQXX AD 4 - {n}AIP BOSNIA AND HERZEGOVINA\nBHANSA\n'
FOOT = '{d}\nAIRAC AMDT {a}\n{d}  \n'


def sheet(prose='', *, second='', amdt=('003/2024', '14 MAR 2024'), amdt2=('005/2024', '09 MAY 2024')):
    """Four invented pages. `prose`: the circuit sentences of the first content page; `second`: those of the page after the table jump."""
    return [
        HEAD.format(n=1) + 'AD 4 VFR AERODROMES\nLQXX - EXAMPLE FIELD\nNote: The following sections in this chapter are intentionally left blank: AD-4.4, AD-4.5\n'
        'LQXX AD 4.1 AERODROME LOCATION INDICATOR AND NAME\n1 ARP coordinates and sit e at AD 450000.00N 0170000.00E\n3 Elevation/Reference temperature 300 FT/20° C\n' + FOOT.format(d=amdt[1], a=amdt[0]),
        HEAD.format(n=2) + 'LQXX AD 4.10 AERODROME OBSTACLES\nLQXX AD 4.12 RUNWAY PHYSICAL CHARACTERISTICS\nObstacle \nID\n01 Hangar\n' + prose + '\nRemark 9: Departure 12 into wind is recommended.\n'
        + FOOT.format(d=amdt[1], a=amdt[0]),
        HEAD.format(n=3) + 'LQXX AD 4.20 LOCAL TRAFFIC REGULATIONS\nPrior permission is required.\nLQXX AD 4.22 FLIGHT PROCEDURES\n' + second + '\n1 ABN/IBN location, characteristics and\nhours of operation\n2 LDI location\n'
        + FOOT.format(d=amdt2[1], a=amdt2[0]),
        HEAD.format(n=4) + 'below 100 M AGL).\nPilots plan their own performance.\n' + FOOT.format(d=amdt2[1], a=amdt2[0]),
    ]


WEST = 'Remark 1: Keep the runway track exactly (no turning) below 100 M AGL.\nRemark 2: WEST traffic pattern ONLY.'
PROCEDURE = ('WEST traffic pattern only due to the vicinity of the quarry and the high power lines.\n'
             'After take-off and on final, do not turn below 100 M AGL (keep the runway track exactly')


@case('K1670', 'AD 4 Bosnia and Herzegovina, SOG-0917: the pages are recognised by the title printed in them and the amendment of each page; the refusals are of the closed list', 'K', static=True, tags=('airways-readers',),
      rule='A document is an AD 4 sheet by what it prints, never by its name; a page without its amendment and its date refuses the set; the reasons are in the closed list')
def k1670(c):
    B = _mod()
    info = B.identify(sheet(WEST, second=PROCEDURE))
    c.eq((info['icao'], info['pages'], info['latest']), ('LQXX', 4, {'amdt': '005/2024', 'date': '2024-05-09'}), what='identify')
    c.eq([(a['page'], a['amdt'], a['date']) for a in info['amendments']], [(1, '003/2024', '2024-03-14'), (2, '003/2024', '2024-03-14'), (3, '005/2024', '2024-05-09'), (4, '005/2024', '2024-05-09')], what='each page its own amendment')
    old = [t.replace('AIRAC AMDT 003/2024', 'NEW EDITION') for t in sheet(WEST)]
    c.eq([a['amdt'] for a in B.identify(old)['amendments']][:2], ['NEW', 'NEW'], what='NEW EDITION')

    def refused(texts):
        try:
            B.identify(texts)
        except B.Refusal as r:
            assert r.reason in B.REASONS, r.reason
            return r.reason
        return 'accepted'
    pages = sheet(WEST)
    c.eq(refused([]), 'not-ad4', what='no page')
    c.eq(refused(['ENR 3.2 - 1AIP BOSNIA AND HERZEGOVINA\nBHANSA\nENR 3.2 AREA NAVIGATION ROUTES']), 'not-ad4', what='another chapter')
    c.eq(refused([t.replace('LQXX AD 4 - 1', 'LQXX AD 4 - 2', 1) for t in pages[:1]] + pages[1:]), 'not-ad4', what='the first page is not the page 1')
    c.eq(refused(pages[:2] + [pages[2].replace('LQXX', 'LQYY', 1)]), 'not-ad4', what='a page of another aerodrome')
    c.eq(refused([pages[0].replace('AIRAC AMDT 003/2024', '')] + pages[1:]), 'no-amendment', what='no amendment')
    c.eq(refused([pages[0].replace('14 MAR 2024', '31 FEB 2024')] + pages[1:]), 'no-amendment', what='an impossible date')
    c.eq(refused(pages * 4), 'too-many-pages', what='too many pages')
    c.eq(refused([pages[0] + 'x' * 100_001] + pages[1:]), 'bad-values', what='a page over the bound')
    c.eq(refused('LQXX AD 4 - 1AIP BOSNIA AND HERZEGOVINA'), 'not-ad4', what='a string is not a list of pages')


@case('K1671', 'AD 4 Bosnia and Herzegovina, SOG-0917: the circuit sentences give side, floor of turns and height in the published unit, and are kept as printed; no hand, no default', 'K', static=True, tags=('airways-readers',),
      rule='Closed vocabulary; nothing converted, nothing defaulted; a sentence is quoted as printed; the hand is never derived from the side')
def k1671(c):
    B = _mod()
    got = B.circuit(sheet(WEST, second=PROCEDURE))
    c.eq((got['icao'], got['state'], got['others']), ('LQXX', 'facts', False), what='state')
    c.eq(got['facts'], {'side': 'west', 'no_turn_below': {'value': 100, 'unit': 'm', 'ref': 'agl'}}, what='facts')
    c.ok(not any('hand' in k for k in got) and not any('hand' in k for k in got['facts']), list(got), 'no hand', what='no hand')
    texts = [q['text'] for q in got['quotes']]
    c.eq(texts[0], 'Remark 1: Keep the runway track exactly (no turning) below 100 M AGL.', what='quote 1 as printed')
    c.ok('WEST traffic pattern only due to the vicinity of the quarry and the high power lines.' in texts, texts, 'the sentence of the procedures', what='quote')
    c.eq(texts[-1], 'After take-off and on final, do not turn below 100 M AGL (keep the runway track exactly…', what='cut where the text layer jumps to a table')
    c.eq((got['amdt'], got['date']), ('005/2024', '2024-05-09'), what='the latest amendment among the pages that hold a sentence')
    c.eq([q['page'] for q in got['quotes']], [2, 2, 3, 3], what='page of each sentence')
    c.ok(not any('Departure 12' in t for t in texts), texts, 'a sentence that does not speak of the circuit is not quoted', what='no stranger')
    # the unit is the published one: feet stay feet, AMSL stays AMSL, a circuit height is read
    ft = B.circuit(sheet('Circuit height 1200 FT AMSL.\nDo not turn below 300 FT AGL on the final.'))
    c.eq(ft['facts'], {'height': {'value': 1200, 'unit': 'ft', 'ref': 'amsl'}, 'no_turn_below': {'value': 300, 'unit': 'ft', 'ref': 'agl'}}, what='feet kept, nothing converted')
    c.eq(B.circuit(sheet('EAST traffic pattern.'))['facts'], {'side': 'east'}, what='a side alone: no floor, no height, no default')
    # one stray space inside a word, as the text layer gives it
    c.eq(B.circuit(sheet('NORTH traf fic pat tern only.'))['facts'], {'side': 'north'}, what='a stray space in a word')


@case('K1672', 'AD 4 Bosnia and Herzegovina, SOG-0917: never a silent cut: an unfiled sentence sets `others`, two sentences that disagree give no fact, a sheet that says nothing is `none`', 'K', static=True, tags=('airways-readers',),
      rule='The vocabulary says what it could not file; a disagreement is not a fact; silence is not an absence')
def k1672(c):
    B = _mod()
    partial = B.circuit(sheet('Circuit height 400 M AGL. Join the circuit overhead the village, keep clear of the quarry.'))
    c.eq((partial['state'], partial['others'], partial['facts']), ('facts', True, {'height': {'value': 400, 'unit': 'm', 'ref': 'agl'}}), what='a recognised and an unfiled sentence')
    only = B.circuit(sheet('Join the circuit overhead the village, keep clear of the quarry.'))
    c.eq((only['state'], only['others'], only['facts'], len(only['quotes'])), ('text-only', True, {}, 1), what='text only')
    clash = B.circuit(sheet('NORTH traffic pattern only.\nRemark 4: SOUTH traffic pattern ONLY.'))
    c.eq((clash['facts'], clash['others'], clash['state']), ({}, True, 'text-only'), what='two sides: no fact')
    clash2 = B.circuit(sheet('Do not turn below 100 M AGL.\nNo turning below 150 M AGL.'))
    c.eq((clash2['facts'], clash2['others']), ({}, True), what='two floors: no fact')
    # a prohibition is never a positive fact (review of Sécurisation): the sentence is quoted, no fact, `others` says so
    for text in ('SOUTH traffic pattern prohibited.', 'Do not use the NORTH traffic pattern.', 'NORTH traffic pattern is not allowed.', 'WEST traffic pattern only if the wind is calm.',
                 'Avoid the EAST traffic pattern.', 'Do not turn below 100 M AGL except on request.'):
        d = B.circuit(sheet(text))
        c.eq((d['facts'], d['others'], d['state'], len(d['quotes'])), ({}, True, 'text-only', 1), what=text)
    ok = B.circuit(sheet('SOUTH traffic pattern ONLY.\nRemark 3: Do not turn below 100 M AGL.'))
    c.eq((ok['facts'], ok['others']), ({'side': 'south', 'no_turn_below': {'value': 100, 'unit': 'm', 'ref': 'agl'}}, False), what='the patterns themselves carry no negation')
    # a value of zero is not a value read
    for text in ('Do not turn below 0 M AGL.', 'Circuit height 0000 FT AMSL.'):
        z = B.circuit(sheet(text))
        c.eq((z['facts'], z['others']), ({}, True), what=text)
    silent = B.circuit(sheet('Remark 9: Departure 12 into wind is recommended.'))
    c.eq((silent['state'], silent['facts'], silent['quotes'], silent['others'], silent['amdt'], silent['date']), ('none', {}, [], False, None, None), what='a sheet that says nothing')
    c.eq(B.circuit(sheet('A tour of the traffic pattern is flown by the instructor.'))['state'], 'text-only', what='a sentence about the pattern that no rule fits: text only')


@case('K1673', 'AD 4 Bosnia and Herzegovina, SOG-0917: the bounds on a hostile sheet (sentences, length, control and invisible characters, no end) and the pure module touches nothing', 'K', static=True, tags=('airways-readers',),
      rule='Pages, sentences, quotes and lengths are bounded; control characters never reach a quote; the module has no file, network or process')
def k1673(c):
    B = _mod()
    many = '\n'.join(f'Remark {i % 90}: NORTH traffic pattern for aircraft {i}.' for i in range(1000))
    got = B.circuit(sheet(many))
    c.ok(len(got['quotes']) <= B.MAX_QUOTES and got['others'] is True, (len(got['quotes']), got['others']), 'at most MAX_QUOTES quotes and `others` says the rest', what='a thousand sentences')
    endless = B.circuit(sheet('WEST traffic pattern\n' + '\n'.join('only ' * 40 for _ in range(400))))
    c.ok(all(len(q['text']) <= B.MAX_QUOTE + 2 for q in endless['quotes']), [len(q['text']) for q in endless['quotes']], 'quotes are bounded', what='a sentence with no end')
    ctl = B.circuit(sheet('WEST traffic pattern only\x00\x07\u2028 for\x85 all.'))
    c.ok(all(ch >= ' ' and ch not in '\x7f\x85\u2028\u2029' for q in ctl['quotes'] for ch in q['text']), ctl['quotes'], 'no control character in a quote', what='control characters')
    # invisible format characters: removed from the quote, and the separator of the reader cannot be forged by the PDF
    inv = B.circuit(sheet('WEST traffic pattern ONLY.\u202eevil\u202c\u200b do not turn below 100 M AGL.'))
    c.ok(all(ch not in '\u202e\u202c\u200b' for q in inv['quotes'] for ch in q['text']), inv['quotes'], 'no bidi or zero-width character in a quote', what='invisible characters')
    forged = B.circuit(sheet('SOUTH traffic pat\u2063tern ONLY.'))
    c.eq((forged['facts'], forged['others']), ({'side': 'south'}, False), what='a forged separator does not cut the sentence')
    src = (ROOT / 'tools' / 'bhansa_ad.py').read_text(encoding='utf-8')
    c.ok(not any(w in src for w in ('open(', 'subprocess', 'socket', 'urllib', 'eval(', 'exec(', '__import__', 'importlib')), 'a forbidden word', 'none', what='the module is pure')
