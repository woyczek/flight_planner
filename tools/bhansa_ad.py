"""The AD 4 sheets of the AIP of Bosnia and Herzegovina (BHANSA), text layer only: what an aerodrome sheet says about the traffic circuit (SOG-0917).

Written FROM `tools/aim_be_enr.py` (the user's word of 11 Dec 2026: a reader written from an existing one): the same shape (pages recognised by the TITLE printed
in them, never by the name of the file; the amendment read at the foot of each page; the text given by the bounded child of `tools/pdf_guard.py`; bounded,
standard library only, a refusal says its reason in a closed list, nothing is ever written here).

What the published sheet looks like (read from the sheets the user dropped, never copied here): one PDF per aerodrome (`LQGO AD 4 - 4 AIP BOSNIA AND HERZEGOVINA`),
each page with its own amendment at the foot (`AIRAC AMDT 006/2023`, or `NEW EDITION`) and its date. The text layer lists the headings of the sections BEFORE their
content, so a sentence is never attributed to a section by its position: it is recognised by its WORDS. The traffic circuit has no field of its own: it is written
in prose (« SOUTH traffic pattern only », « do not turn below 100 M AGL », « Remark 2: SOUTH traffic pattern ONLY. »), once in the remarks of the obstacles and once
in the flight procedures.

What the reader gives (`circuit`): a CLOSED vocabulary of facts, and the sentences themselves.
  * `side`: `north | south | east | west`, from « <side> traffic pattern » only. The HAND (left / right) is never derived from it.
  * `no_turn_below`: `{ value, unit: 'm' | 'ft', ref: 'agl' | 'aal' | 'amsl' | 'asfc' }`, from « do not turn below N M AGL » / « (no turning) below N M AGL ».
  * `height`: the same shape, from « circuit height N M AGL » (the vocabulary knows it; the sheets read so far do not print it).
  * a published unit is kept as published: nothing is converted, nothing is defaulted. A value that two sentences give differently is NOT a fact (`others`); a value of 0 is not a value; a sentence that carries a negation or a restriction beyond the pattern (« SOUTH traffic pattern prohibited », « do not use the NORTH pattern ») files NO fact: it is quoted, `others` is true.
  * `quotes`: the sentences that speak of the circuit, as printed (page and amendment of each), bounded; the screen puts them in a block by `textContent`, as DATA.
  * `others`: true when a sentence that speaks of the circuit says something the vocabulary did not file (the screen then says so: never a silent cut).
  * `state`: `facts` (at least one fact), `text-only` (sentences but no fact), `none` (no sentence: the sheet SAYS NOTHING; that is never an absence of circuit).

Untrusted input (the PDF comes from the user's folder): pages, lines, characters, sentences and quotes are all bounded; the patterns are fixed (no pattern is built
from the text), linear (a letter may be followed by one optional space, never a nested repeat); a refusal is in the closed list REASONS. Standard library only."""
import bisect
import re

import eaip_annexe15 as core

SOURCE = 'AIP Bosnia and Herzegovina (BHANSA), AD 4'
MAX_PAGES = 12              # an AD 4 sheet is 4 to 6 pages
MAX_LINE = 400
MAX_PAGE_CHARS = 100_000
MAX_SENTENCE = 600          # a sentence is cut here BEFORE any pattern is applied to it
MAX_QUOTES = 6
MAX_QUOTE = 300
REASONS = ('not-ad4', 'no-amendment', 'too-many-pages', 'bad-values')      # the CLOSED list of the refusals
SIDES = ('north', 'south', 'east', 'west')
UNITS = ('m', 'ft')
REFS = ('agl', 'aal', 'amsl', 'asfc')
STATES = ('facts', 'text-only', 'none')


class Refusal(ValueError):
    """A refusal of the closed list REASONS, with its sentence in plain words."""

    def __init__(self, reason, message):
        super().__init__(message)
        self.reason, self.message = reason, message


def _w(word):
    """A word where PDF extraction may have dropped one stray space between two letters (« bor der », « b alloons »): one optional space per letter, never a repeat."""
    return r'\s?'.join(re.escape(c) for c in word)


_HEAD = re.compile(r'(LQ[A-Z]{2}) AD 4 - ?(\d{1,3}) ?AIP [A-Z ]{4,30}HERZEGOVINA')
_FIRST = re.compile(r'AD 4 [A-Z ]{3,40}|LQ[A-Z]{2} - [A-Z ,.-]{3,60}|Note: The following sections')
_AMDT = re.compile(r'AIRAC AMDT (\d{3})/(20\d\d)|AMDT (\d{3})/(20\d\d)|(NEW EDITION)')
_DAY = re.compile(r'(\d{1,2}) ([A-Z]{3}) (20\d\d)')
_SECTION = re.compile(r'LQ[A-Z]{2} AD 4\.\d{1,2} [A-Z ,/&()-]{3,90}')
_INVISIBLE = ((0, 8), (0x0b, 0x1f), (0x7f, 0x9f), (0x200b, 0x200f), (0x2028, 0x202e), (0x2060, 0x206f), (0xfeff, 0xfeff), (0xfff9, 0xfffb))      # controls, zero-width, bidi, line / paragraph separators, word joiner and the invisible operators, BOM, interlinear marks (as frame/lib/untrusted.js)
_CTRL = re.compile('[' + ''.join(chr(a) + '-' + chr(b) for a, b in _INVISIBLE) + ']')      # each is a SPACE in a line (a quote is shown by textContent, but must not carry one, and a PDF cannot forge the separator below)
_DENY = re.compile(r'(?i)\b(?:not|no|never|prohibited|forbidden|except|unless|avoid|closed|only if)\b')      # what is left of a sentence once the three patterns are taken out: a negation or a restriction turns the sentence into text only
_NOISE = re.compile(r'BHANSA|THIS PAGE INTENTIONALLY LEFT BLANK')
_ROW = re.compile(r'\d{1,2} [A-Z]')      # a line that opens a numbered table row (« 1 ABN/IBN location »): the text layer jumps there, a sentence never runs on into it
_BREAK = chr(0x2063)      # the invisible separator that marks such a jump in the joined text
_CUT = re.compile(r'(?<=[.;])\s+(?=[A-Z(])|\s+(?=Remark \d{1,2}:)|\s*' + _BREAK + r'\s*')
_TRIGGER = re.compile(r'(?i)' + _w('pattern') + '|' + _w('circuit') + r'|\b' + _w('turn'))
_UNIT = r'(M|FT)\s+(AGL|AAL|AMSL|ASFC)\b'
_SIDE = re.compile(r'(?i)\b(NORTH|SOUTH|EAST|WEST)\s+' + _w('traffic') + r'\s+' + _w('pattern'))
_NOTURN = re.compile(r'(?i)(?:do\s+not\s+' + _w('turn') + r'|no\s+' + _w('turn') + r'(?:s|ing)?)\)?\s+below\s+(\d{1,4})\s*' + _UNIT)
_HEIGHT = re.compile(r'(?i)(?:' + _w('circuit') + '|' + _w('traffic') + r'\s+' + _w('pattern') + r')\s+(?:height|altitude)\s*(?:is|:)?\s*(\d{2,5})\s*' + _UNIT)


def _lines(text):
    t = str(text or '')
    if len(t) > MAX_PAGE_CHARS:
        raise Refusal('bad-values', 'a page is longer than the bound: this is not an AD 4 sheet')
    return [s for s in (' '.join(_CTRL.sub(' ', ln).split())[:MAX_LINE] for ln in t.splitlines()) if s]


def _foot(lines):
    """{ amdt: '006/2023' | 'NEW', date } read at the foot of a page, or None."""
    amdt = date = None
    for ln in lines[-6:]:
        m = _AMDT.fullmatch(ln)
        if m:
            amdt = 'NEW' if m.group(5) else f'{m.group(1) or m.group(3)}/{m.group(2) or m.group(4)}'
        d = _DAY.fullmatch(ln)
        if d and not date:
            date = core.date_of(d.group(1), d.group(2), d.group(3))
    return {'amdt': amdt, 'date': date} if amdt and date else None


def identify(texts):
    """{ icao, pages, amendments: [{ page, amdt, date }], latest: { amdt, date } } from the TEXT of the pages (a list of texts, one per page).
    Refusal: not-ad4 (the first page does not carry « <ICAO> AD 4 - 1 AIP BOSNIA AND HERZEGOVINA » or another page carries another aerodrome), too-many-pages, no-amendment (a page without its
    amendment and its date: the set is not taken), bad-values (a page over the bound)."""
    if not isinstance(texts, (list, tuple)) or not texts:
        raise Refusal('not-ad4', 'no readable page')
    if len(texts) > MAX_PAGES:
        raise Refusal('too-many-pages', f'more than {MAX_PAGES} pages: this is not an AD 4 sheet')
    icao, amendments = None, []
    for i, text in enumerate(texts, 1):
        lines = _lines(text)
        head = next((m for m in (_HEAD.fullmatch(ln) for ln in lines[:4]) if m), None)
        if not head or (i == 1 and head.group(2) != '1'):
            raise Refusal('not-ad4', f'page {i} does not carry the header « LQxx AD 4 - n AIP BOSNIA AND HERZEGOVINA »')
        if i == 1 and not any(_FIRST.match(ln) for ln in lines[1:6]):
            raise Refusal('not-ad4', 'the first page does not open an AD 4 sheet')
        if icao is None:
            icao = head.group(1)
        elif head.group(1) != icao:
            raise Refusal('not-ad4', f'page {i} is the sheet of another aerodrome')
        foot = _foot(lines)
        if not foot:
            raise Refusal('no-amendment', f'page {i} has no amendment with its date (« AIRAC AMDT 006/2023 », « 13 JUL 2023 »): the set is not taken')
        amendments.append({'page': i, **foot})
    latest = max(amendments, key=lambda a: (a['date'], a['amdt']))
    return {'icao': icao, 'pages': len(texts), 'amendments': amendments, 'latest': {'amdt': latest['amdt'], 'date': latest['date']}}


def _clean(text):
    """The lines of a page that carry content: no header, no foot, no heading of a section, no « BHANSA »."""
    out = []
    for ln in _lines(text):
        if _HEAD.fullmatch(ln) or _AMDT.fullmatch(ln) or _DAY.fullmatch(ln) or _SECTION.fullmatch(ln) or _NOISE.fullmatch(ln):
            continue
        out.append(ln)
    return out


def _sentences(texts, amendments):
    """[(sentence, page)] : the content of all the pages joined (a sentence may run over a page break), cut at « . » / « ; » before a capital and before « Remark n: »."""
    buf, marks = [], []
    size = 0
    for i, text in enumerate(texts, 1):
        for ln in _clean(text):
            if _ROW.match(ln):
                ln = _BREAK + ' ' + ln
            marks.append((size, i))
            buf.append(ln)
            size += len(ln) + 1
    joined = ' '.join(buf)
    starts = [0] + [m.end() for m in _CUT.finditer(joined)]
    ends = [m.start() for m in _CUT.finditer(joined)] + [len(joined)]
    offsets = [m[0] for m in marks]
    out = []
    for a, b in zip(starts, ends):
        k = bisect.bisect_right(offsets, a) - 1
        s = joined[a:b].strip()
        if s:
            out.append((s[:MAX_SENTENCE], marks[max(k, 0)][1]))
    return out


def _fact(values):
    """The one value that every sentence gives, or None (none, or two different ones: never a fact)."""
    return next(iter(values)) if len(values) == 1 else None


def circuit(texts):
    """What the sheet says about the traffic circuit: { icao, source, state, facts: { side?, no_turn_below?, height? }, others, quotes: [{ text, page, amdt }], amdt, date } (see the header).
    `amdt` and `date`: the latest amendment among the pages that hold a sentence about the circuit (None when there is none). Raises Refusal as `identify` does."""
    info = identify(texts)
    foot = {a['page']: a for a in info['amendments']}
    sides, noturn, heights = set(), set(), set()
    others = False
    quotes = []
    for sentence, page in _sentences(texts, info['amendments']):
        if not _TRIGGER.search(sentence):
            continue
        rest = sentence
        found = []
        for rx, bag in ((_SIDE, sides), (_NOTURN, noturn), (_HEIGHT, heights)):
            for m in rx.finditer(sentence):
                if rx is _SIDE:
                    found.append((bag, m.group(1).lower()))
                elif int(m.group(1)) < 1:
                    others = True      # a value of 0 is not a value read
                else:
                    found.append((bag, (int(m.group(1)), m.group(2).lower(), m.group(3).lower())))
            rest = rx.sub(' ', rest)
        if _DENY.search(rest):
            others = True      # « SOUTH traffic pattern prohibited », « do not use the NORTH pattern »: the sentence is quoted, it files NO fact
        else:
            for bag, value in found:
                bag.add(value)
        if _TRIGGER.search(rest):
            others = True
        if len(quotes) < MAX_QUOTES:
            text = sentence if len(sentence) <= MAX_QUOTE else sentence[:MAX_QUOTE].rstrip() + '…'
            if text[-1] not in '.;)…':
                text += '…'      # the text layer left the sentence there (a table follows): the quote says it is cut
            if not any(q['text'] == text for q in quotes):
                quotes.append({'text': text, 'page': page, 'amdt': foot[page]['amdt']})
        else:
            others = True
    facts = {}
    side = _fact(sides)
    if side in SIDES:
        facts['side'] = side
    for key, bag in (('no_turn_below', noturn), ('height', heights)):
        v = _fact(bag)
        if v:
            facts[key] = {'value': v[0], 'unit': v[1], 'ref': v[2]}
    if len(sides) > 1 or len(noturn) > 1 or len(heights) > 1:
        others = True      # two sentences that disagree: no fact, the sentences say it
    pages = {q['page'] for q in quotes}
    latest = max((foot[p] for p in pages), key=lambda a: (a['date'], a['amdt']), default=None)
    return {'icao': info['icao'], 'source': SOURCE, 'state': 'facts' if facts else ('text-only' if quotes else 'none'), 'facts': facts, 'others': bool(others),
            'quotes': quotes, 'amdt': latest['amdt'] if latest else None, 'date': latest['date'] if latest else None}
