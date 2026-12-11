"""Area K - the reader of the AD 4 sheets of Bosnia and Herzegovina, traffic circuit written in prose (`tools/bhansa_ad.py`, SOG-0917).

Every page below is INVENTED on the same STRUCTURE as the real sheet (header with « AD 4 - n », section headings listed before their content, the numbered table rows
of the neighbouring sections in between, the amendment and the date at the foot of each page, a stray space inside a word); aerodrome, sentences and values are invented.

Rules covered
  * K1670 the recognition: the title printed in the pages (never a file name), the amendment of each page, `NEW EDITION`; the refusals of the closed list;
  * K1671 the vocabulary: side, floor of turns, height, in the unit PUBLISHED (nothing converted, nothing defaulted), the sentences as printed, a sentence run over a page break,
    cut where the text layer jumps to a table, no hand ever;
  * K1672 « never a silent cut »: a sentence the vocabulary cannot file sets `others`; two sentences that disagree give no fact; a sheet that says nothing is `none`, never an absence;
  * K1673 the bounds on hostile input: pages, a page of a million characters, a thousand sentences, control characters, a sentence with no end.
  * K1674 the file of the facts (`tools/bhansa_facts.py`, lot 2): its name holds nothing but the ICAO code and two days, its content nothing but the facts, the bounded quotes, the page
    and the amendment, and the strict validation refuses every other shape;
  * K1675 the folder `sia/zones/ba/`: the atomic write, one set kept per aerodrome (the latest amendment), a file written by someone else (not JSON, NaN, too large, a name that does not say
    what it holds, an invalid field) is ignored, never repaired;
  * K1676 the way in: the deposit recognises the sheet by its title and keeps the FACTS only, a PDF that is not an AD 4 sheet goes on, a refusal says its reason, and `base/charts { action: 'circuit-text' }`
    reads the folder (read only, closed arguments);
  * K1677 `AeroDB.circuitText(icao)` (the page): the answer of the launcher is revalidated field by field (a file of the data repository is not trusted), the verdict is `text-side`, `text-only`
    or `none`, never a hand; one field out of its form refuses the whole answer; a busy launcher is asked again.
"""
import os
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


def _facts():
    tools = str(ROOT / 'tools')
    if tools not in sys.path:
        sys.path.insert(0, tools)
    import bhansa_facts
    return bhansa_facts


def _doc(F, B, texts, deposited='2026-12-11'):
    return F.document('LQXX', B.circuit(texts), B.identify(texts)['latest'], deposited)


@case('K1674', 'AD 4 Bosnia and Herzegovina, SOG-0917 lot 2: the file of the facts has a name that holds nothing but the ICAO code and two days, a content that holds nothing but the facts, and a strict validation', 'K', static=True,
      tags=('airways-readers',), rule='The three guards of the ergonomist: no name of PDF or path in the name, only facts + bounded quotes + page + amendment, nothing that a session commits')
def k1674(c):
    B, F = _mod(), _facts()
    doc = _doc(F, B, sheet(WEST, second=PROCEDURE))
    c.eq(sorted(doc), sorted(F.KEYS), what='the keys: nothing else')
    c.eq(F.file_name('LQXX', doc['sheet_date'], doc['deposited']), 'bhansa_ad4_LQXX_20240509_20261211.json', what='the name')
    for bad in (('LQXX', '2024-05-09', '../x'), ('LQXX', '2024-05-09', '2026-12-11/..'), ('../LQ', '2024-05-09', '2026-12-11'), ('LQXX', '2024-13-09', '2026-12-11'), ('EDDF', '2024-05-09', '2026-12-11'),
                ('LQXX', None, '2026-12-11'), (None, '2024-05-09', '2026-12-11'), ('LQXX\n', '2024-05-09', '2026-12-11')):
        c.eq(F.file_name(*bad), None, what=f'name of {bad!r}')
    c.eq(F.validate(doc), doc, what='a document passes as it is')
    none = _doc(F, B, sheet('Remark 9: Departure 12 into wind is recommended.'))
    c.eq((none['state'], none['quotes'], none['amdt'], none['sheet_amdt']), ('none', [], None, '005/2024'), what='a sheet that says nothing is kept as silence, with the amendment of the sheet')

    def bent(**kw):
        d = dict(doc)
        d.update(kw)
        return F.validate(d)
    for label, d in (('extra key', {**doc, 'pdf': 'x'}), ('missing key', {k: v for k, v in doc.items() if k != 'quotes'}), ('version as a boolean', {**doc, 'version': True}),
                     ('another source', {**doc, 'source': 'x'}), ('icao', {**doc, 'icao': 'EDDF'}), ('state', {**doc, 'state': 'maybe'}), ('others as a number', {**doc, 'others': 1}),
                     ('side', {**doc, 'facts': {'side': 'up'}}), ('fact key', {**doc, 'facts': {**doc['facts'], 'hand': 'left'}}), ('a value of zero', {**doc, 'facts': {'no_turn_below': {'value': 0, 'unit': 'm', 'ref': 'agl'}}}),
                     ('a unit', {**doc, 'facts': {'no_turn_below': {'value': 100, 'unit': 'km', 'ref': 'agl'}}}), ('a huge value', {**doc, 'facts': {'no_turn_below': {'value': 10 ** 400, 'unit': 'm', 'ref': 'agl'}}}),
                     ('a float value', {**doc, 'facts': {'no_turn_below': {'value': 100.5, 'unit': 'm', 'ref': 'agl'}}}), ('too many quotes', {**doc, 'quotes': doc['quotes'] * 4}),
                     ('a long quote', {**doc, 'quotes': [{**doc['quotes'][0], 'text': 'x' * 400}]}), ('an invisible character', {**doc, 'quotes': [{**doc['quotes'][0], 'text': 'a' + chr(0x202e) + 'b'}]}),
                     ('a page', {**doc, 'quotes': [{**doc['quotes'][0], 'page': 99}]}), ('an extra key in a quote', {**doc, 'quotes': [{**doc['quotes'][0], 'html': '<b>'}]}),
                     ('a date', {**doc, 'date': '2024-02-31'}), ('amdt without date', {**doc, 'date': None}), ('facts but state none', {**doc, 'state': 'none'}),
                     ('text-only with a fact', {**doc, 'state': 'text-only'}), ('not a dict', [doc]), ('the amendment', {**doc, 'sheet_amdt': '5/24'})):
        c.eq(F.validate(d), None, what=label)
    c.eq(bent(others=True)['others'], True, what='a valid change passes')
    big = F.safe_dump(doc)
    c.ok(len(big) < 4096 and b'pdf' not in big.lower(), len(big), 'a small file, no PDF in it', what='size')


@case('K1675', 'AD 4 Bosnia and Herzegovina, SOG-0917 lot 2: the folder `sia/zones/ba/`: atomic write, one set per aerodrome, and a file written by someone else is ignored, never repaired', 'K', static=True, tags=('airways-readers',),
      rule='The data repository is not trusted: every field is revalidated, a name that does not say what the file holds is ignored, silence is `none`, never an absence of circuit')
def k1675(c):
    import json
    import tempfile
    import datetime
    B, F = _mod(), _facts()
    T = datetime.date(2026, 12, 20)
    W = lambda *a: F.write(*a, today=T)      # noqa: E731
    R = lambda *a: F.read(*a, today=T)      # noqa: E731
    with tempfile.TemporaryDirectory() as tmp:
        c.eq(R(tmp, 'LQXX'), {'state': 'none'}, what='no folder')
        texts = sheet(WEST, second=PROCEDURE)
        res = W(tmp, 'LQXX', B.circuit(texts), B.identify(texts)['latest'], '2026-12-11')
        folder = os.path.join(tmp, 'sia', 'zones', 'ba')
        c.eq((res, sorted(os.listdir(folder))), ({'name': 'bhansa_ad4_LQXX_20240509_20261211.json', 'state': 'new'}, ['bhansa_ad4_LQXX_20240509_20261211.json']), what='written, no part file left')
        got = R(tmp, 'LQXX')
        c.eq((got['state'], got['circuit']['facts']), ('ok', {'side': 'west', 'no_turn_below': {'value': 100, 'unit': 'm', 'ref': 'agl'}}), what='read back')
        c.eq(R(tmp, 'LQYY'), {'state': 'none'}, what='another aerodrome')
        c.eq(R(tmp, 'EDDF'), {'state': 'none'}, what='not a Bosnian code')
        # a newer amendment replaces; an older deposit does not
        newer = sheet(WEST, second=PROCEDURE, amdt2=('009/2024', '10 OCT 2024'))
        c.eq(W(tmp, 'LQXX', B.circuit(newer), B.identify(newer)['latest'], '2026-12-12')['state'], 'new', what='a newer amendment')
        c.eq(sorted(os.listdir(folder)), ['bhansa_ad4_LQXX_20241010_20261212.json'], what='one set kept per aerodrome')
        c.eq(W(tmp, 'LQXX', B.circuit(texts), B.identify(texts)['latest'], '2026-12-13')['state'], 'older', what='an older amendment dropped at once')
        c.eq(sorted(os.listdir(folder)), ['bhansa_ad4_LQXX_20241010_20261212.json'], what='the newer one stays')
        c.eq(R(tmp, 'LQXX')['circuit']['sheet_date'], '2024-10-10', what='the latest read')
        # files written by someone else
        good = open(os.path.join(folder, 'bhansa_ad4_LQXX_20241010_20261212.json'), 'rb').read()
        put = lambda name, body: open(os.path.join(folder, name), 'wb').write(body)      # noqa: E731
        put('bhansa_ad4_LQXX_20991231_20991231.json', b'{ not json')
        put('bhansa_ad4_LQXX_20990101_20990101.json', good.replace(b'"others":false', b'"others":NaN'))
        put('bhansa_ad4_LQXX_20980101_20980101.json', b'x' * (F.MAX_FILE_BYTES + 1))
        put('bhansa_ad4_LQXX_20970101_20970101.json', good)      # the name says 2097, the content says 2024: ignored
        d = json.loads(good)
        d['facts'] = {'side': 'down'}
        put('bhansa_ad4_LQXX_20960101_20961212.json', json.dumps(d).encode())
        put('notes.json', good)
        put('bhansa_ad4_LQXX_20241010_20261212.json.bak', good)
        got = R(tmp, 'LQXX')
        c.eq((got['state'], got['circuit']['sheet_date'], got['circuit']['deposited']), ('ok', '2024-10-10', '2026-12-12'), what='every forged file is ignored, the real one is read')
        for n in os.listdir(folder):
            if n != 'bhansa_ad4_LQXX_20241010_20261212.json':
                os.remove(os.path.join(folder, n))
        # nothing to say is silence, kept as such
        quiet = sheet('Remark 9: Departure 12 into wind is recommended.')
        W(tmp, 'LQZZ', B.circuit(quiet), B.identify(quiet)['latest'], '2026-12-11')
        c.eq((R(tmp, 'LQZZ')['circuit']['state'], R(tmp, 'LQZZ')['circuit']['quotes']), ('none', []), what='a sheet that says nothing')
        # review of Sécurisation: a junk file with a late name is never counted nor does it make us delete the real ones; names that are not ours never hide a real one
        quiet_name = 'bhansa_ad4_LQXX_29991231_29991231.json'
        put(quiet_name, b'{"junk": 1}')
        put('bhansa_ad4_LQXX_20241231_20261220.json', b'{"junk": 1}')      # a plausible name, junk content
        for k in range(500):
            put(f'aaa{k:04d}.txt', b'x')
        again = sheet(WEST, second=PROCEDURE, amdt2=('011/2024', '12 DEC 2024'))
        res = W(tmp, 'LQXX', B.circuit(again), B.identify(again)['latest'], '2026-12-14')
        c.eq(res['state'], 'new', what='a real deposit is not made `older` by a junk file')
        left = sorted(n for n in os.listdir(folder) if n.startswith('bhansa_ad4_LQXX'))
        c.eq(left, ['bhansa_ad4_LQXX_20241212_20261214.json', 'bhansa_ad4_LQXX_20241231_20261220.json', quiet_name], what='only the valid older file was removed; junk is never removed by us')
        c.eq(R(tmp, 'LQXX')['circuit']['sheet_date'], '2024-12-12', what='the junk with the latest name does not win')
        # a valid file in its form but dated in the future does not win either, and a deposit dated in the future is not written
        d = json.loads(open(os.path.join(folder, 'bhansa_ad4_LQXX_20241212_20261214.json'), 'rb').read())
        d['sheet_date'], d['deposited'] = '2030-01-01', '2030-01-02'
        put('bhansa_ad4_LQXX_20300101_20300102.json', json.dumps(d).encode())
        c.eq(R(tmp, 'LQXX')['circuit']['sheet_date'], '2024-12-12', what='a file dated in the future is not read')
        try:
            W(tmp, 'LQXX', B.circuit(again), B.identify(again)['latest'], '2030-01-02')
            c.ok(False, 'written', 'refused', what='a deposit dated in the future')
        except ValueError:
            pass
        for n in os.listdir(folder):
            if n.startswith('aaa') or n in (quiet_name, 'bhansa_ad4_LQXX_20241231_20261220.json', 'bhansa_ad4_LQXX_20300101_20300102.json'):
                os.remove(os.path.join(folder, n))
        # a link in place of the folder is not followed
        other = os.path.join(tmp, 'elsewhere')
        os.makedirs(other)
        with tempfile.TemporaryDirectory() as tmp2:
            try:
                os.symlink(other, os.path.join(tmp2, 'sia'))
            except (OSError, NotImplementedError):
                return      # no symbolic link on this system: the rest cannot be tried here
            c.eq(R(tmp2, 'LQXX'), {'state': 'none'}, what='a link is not followed')
            try:
                W(tmp2, 'LQXX', B.circuit(texts), B.identify(texts)['latest'], '2026-12-11')
                c.ok(False, 'written', 'refused', what='a link at data/sia')
            except OSError:
                pass
            c.eq(os.listdir(other), [], what='nothing was created behind the link')


@case('K1676', 'AD 4 Bosnia and Herzegovina, SOG-0917 lot 2: the deposit recognises the sheet by its title and keeps the facts only; `base/charts { action: circuit-text }` reads the folder', 'K', static=True, tags=('airways-readers',),
      rule='A PDF that is not an AD 4 sheet goes on to the other readers; a refusal says its reason; the PDF is not kept; the verb is read only with closed arguments')
def k1676(c):
    import datetime
    import importlib.util
    import tempfile
    B, F = _mod(), _facts()
    import base_upload as U
    day = datetime.date(2026, 12, 11)
    texts = sheet(WEST, second=PROCEDURE)
    rec = U._bhansa_ad(None, None, day, texts)
    c.eq((rec['source'], rec['zone'], rec['name'], rec['cycle']), ('bhansa', 'ba', 'bhansa_ad4_LQXX_20240509_20261211.json', None), what='recognised by its title')
    c.eq((rec['bhansa']['icao'], rec['bhansa']['circuit']['state'], rec['bhansa']['sheet']), ('LQXX', 'facts', {'amdt': '005/2024', 'date': '2024-05-09'}), what='the facts')
    c.eq(U._bhansa_ad(None, None, day, ['ENR 3.2 - 1AIP BELGIUM AND LUXEMBOURG\nENR 3.2 Area Navigation Routes']), None, what='another document goes on')
    c.eq(U._bhansa_ad(None, None, day, []), None, what='no page')
    try:
        U._bhansa_ad(None, None, day, [texts[0].replace('AIRAC AMDT 003/2024', '')] + texts[1:])
        c.ok(False, 'accepted', 'refused', what='no amendment')
    except U.Refused as r:
        c.eq((r.reason, r.code), ('unrecognised', 'no-amendment'), what='a refusal says its reason')
    with tempfile.TemporaryDirectory() as tmp:
        base = os.path.realpath(tmp)
        out = U._write_bhansa(base, rec, 1234, 'a' * 64)
        c.eq((out['ok'], out['source'], out['zone'], out['name'], out['icao'], out['circuit'], out['kept']), (True, 'bhansa', 'ba', 'bhansa_ad4_LQXX_20240509_20261211.json', 'LQXX', 'facts', True), what='the answer of the deposit')
        c.eq(sorted(os.listdir(os.path.join(base, 'sia', 'zones', 'ba'))), ['bhansa_ad4_LQXX_20240509_20261211.json'], what='only the facts file: no PDF kept')
        spec = importlib.util.spec_from_file_location('regen_base_charts_bhansa', ROOT / 'tools' / 'regen' / 'base_charts.py')
        V = importlib.util.module_from_spec(spec)
        sys.path.insert(0, str(ROOT / 'tools'))
        spec.loader.exec_module(V)
        c.eq(V.check_read({'action': 'circuit-text', 'icao': 'LQXX'}), {'action': 'circuit-text', 'icao': 'LQXX'}, what='the arguments')
        for bad in ({'action': 'circuit-text'}, {'action': 'circuit-text', 'icao': 'lqxx'}, {'action': 'circuit-text', 'icao': 'LQXX', 'path': '/x'}, {'action': 'circuit-text', 'icao': '../..'}):
            c.eq(V.check_read(bad), None, what=f'refused {bad}')
        got = V.read(None, {'action': 'circuit-text', 'icao': 'LQXX'}, {'data': base})
        c.eq((got['state'], got['circuit']['facts']['side']), ('ok', 'west'), what='the verb reads the folder')
        c.eq(V.read(None, {'action': 'circuit-text', 'icao': 'LQAB'}, {'data': base}), {'state': 'none'}, what='an aerodrome with no file')


@case('K1677', 'AeroDB.circuitText(icao) (SOG-0917 lot 2): the circuit written in the AD 4 sheet of Bosnia and Herzegovina is revalidated by the page, the verdict is « text-side », « text-only » or « none », never a hand', 'K', tags=('aerodb',),
      phone=False, rule='A file of the data repository is not trusted: one field out of its form refuses the whole answer; a side is not a hand; silence is `none`, never an absence')
def k1677(c):
    c.page.goto(f'{c.base}/frame/aerodb/test/procedures.html', wait_until='load')
    r = c.js("""async () => {
      const reader = { read: async () => null, list: async () => [], watch: () => () => {} }, asked = [];
      const quote = (text, page = 3, amdt = '005/2024') => ({ text, page, amdt });
      const good = { schema: 'bhansa-ad4-circuit', version: 1, icao: 'LQXX', source: 'AIP Bosnia and Herzegovina (BHANSA), AD 4', sheet_amdt: '005/2024', sheet_date: '2024-05-09', amdt: '005/2024', date: '2024-05-09',
        deposited: '2026-12-11', state: 'facts', facts: { side: 'west', no_turn_below: { value: 100, unit: 'm', ref: 'agl' } }, others: false, quotes: [quote('Remark 2: WEST traffic pattern ONLY.')] };
      const mk = (answers, info = {}) => AeroDB.create({ reader, lnmperf: false, launcher: info === null ? null : { info: () => info, request: async () => null,
        job: async (route, body) => { asked.push([route, JSON.stringify(body)]); return { state: 'done', result: answers.shift() }; } } });
      const run = async (answers, icao = 'lqxx') => mk(answers).circuitText(icao, { wait: async () => {} });
      const out = {};
      out.good = await run([{ state: 'ok', circuit: good }]);
      out.textOnly = await run([{ state: 'ok', circuit: { ...good, state: 'text-only', facts: {} } }]);
      out.silence = await run([{ state: 'ok', circuit: { ...good, state: 'none', facts: {}, quotes: [], amdt: null, date: null } }]);
      out.none = await run([{ state: 'none' }]);
      out.busy = (await run([{ ok: false, reason: 'busy' }, { state: 'ok', circuit: good }])).state;
      const bad = [{ ...good, pdf: 'x' }, { ...good, version: 2 }, { ...good, version: true }, { ...good, icao: 'LQYY' }, { ...good, source: 'x' }, { ...good, state: 'maybe' }, { ...good, others: 1 }, { ...good, sheet_date: '2024-02-31' },
        { ...good, sheet_amdt: '5/24' }, { ...good, amdt: null }, { ...good, facts: { side: 'up' } }, { ...good, facts: { hand: 'left' } }, { ...good, facts: { side: 'west', hand: 'MG' } },
        { ...good, facts: { no_turn_below: { value: 0, unit: 'm', ref: 'agl' } } }, { ...good, facts: { no_turn_below: { value: 1e400, unit: 'm', ref: 'agl' } } }, { ...good, facts: { no_turn_below: { value: 100.5, unit: 'm', ref: 'agl' } } },
        { ...good, facts: { no_turn_below: { value: 100, unit: 'km', ref: 'agl' } } }, { ...good, facts: { no_turn_below: { value: 100, unit: 'm', ref: 'agl', extra: 1 } } }, { ...good, facts: { side: 'west' }, state: 'text-only' },
        { ...good, state: 'none' }, { ...good, quotes: [] }, { ...good, quotes: Array.from({ length: 7 }, () => quote('x')) }, { ...good, quotes: [quote('x'.repeat(303))] }, { ...good, quotes: [quote('a\u202eb')] },
        { ...good, quotes: [quote('a\u200bb')] }, { ...good, quotes: [quote('')] }, { ...good, quotes: [quote('x', 13)] }, { ...good, quotes: [{ ...quote('x'), html: '<b>' }] }, { ...good, quotes: ['x'] }, { ...good, quotes: 'x' }];
      out.bad = [];
      for (const [i, b] of bad.entries()) { const x = await run([{ state: 'ok', circuit: b }]); if (x.state !== 'refused' || x.reason !== (Array.isArray(b.quotes) && b.quotes.length > 6 ? 'bound' : 'shape')) out.bad.push(i + ':' + x.state + ':' + x.reason); }
      out.nbad = bad.length;
      out.extra = (await run([{ state: 'ok', circuit: good, path: '/x' }])).state;
      out.noneExtra = (await run([{ state: 'none', path: '/x' }])).state;
      out.shapes = [];
      for (const x of ['x', null, [], 7]) out.shapes.push((await run([x])).state);
      const before = asked.length;
      out.badIcao = [(await run([{ state: 'ok', circuit: good }], 'EDDF')).state, (await run([{ state: 'ok', circuit: good }], 'lq')).state, (await run([{ state: 'ok', circuit: good }], '')).state];
      out.askedForBad = asked.length - before;
      out.paired = (await mk([{ state: 'ok', circuit: good }], { lan: true }).circuitText('LQXX')).state;
      out.noLauncher = (await mk([{ state: 'ok', circuit: good }], null).circuitText('LQXX')).state;
      out.body = asked[0];
      out.keys = Object.keys(out.good.circuit).sort();
      return out;
    }""")
    g = r['good']
    c.eq((g['state'], g['verdict'], g['circuit']['facts'], g['circuit']['icao'], g['circuit']['amdt'], g['circuit']['date'], g['circuit']['quotes']),
         ('ok', 'text-side', {'side': 'west', 'no_turn_below': {'value': 100, 'unit': 'm', 'ref': 'agl'}}, 'LQXX', '005/2024', '2024-05-09', [{'text': 'Remark 2: WEST traffic pattern ONLY.', 'page': 3, 'amdt': '005/2024'}]), what='the circuit as read')
    c.ok(not any('hand' in k.lower() for k in r['keys']), r['keys'], 'no hand in the answer', what='no hand')
    c.eq((r['textOnly']['verdict'], r['silence']['verdict'], r['none']), ('text-only', 'none', {'state': 'none'}), what='the verdicts')
    c.eq(r['busy'], 'ok', what='a busy launcher is asked again')
    c.eq((r['bad'], r['nbad']), ([], 30), what='one field out of its form refuses the whole answer')
    c.eq((r['extra'], r['noneExtra'], r['shapes']), ('refused', 'refused', ['unavailable'] * 4), what='an extra key, and an answer that is not an object')
    c.eq((r['badIcao'], r['askedForBad']), (['none', 'none', 'none'], 0), what='a code that is not a Bosnian one is never asked')
    c.eq((r['paired'], r['noLauncher']), ('paired', 'no-launcher'), what='paired or without a launcher')
    c.eq(r['body'], ['regen/job', '{"set":"base","verb":"charts","args":{"action":"circuit-text","icao":"LQXX"}}'], what='the job asked')
