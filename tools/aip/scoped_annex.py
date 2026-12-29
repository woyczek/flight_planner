"""READS: supplied original HTML texts and closed layout parameters.
WRITES: none; returns source identity and cell facts for data/sia/<zone>/<filename>.geojson assembly.
Scoped Annex tables reuse the shared point registry and leg kernels. No IO.
"""
import math
import re
from aip.common import Refusal, lines_of
from aip.html_tables import text_of, point_of
from aip.paired_cover import Metadata
import eaip_annexe15 as core

MAX_MEMBER = 8000000
MAX_TOTAL = 64000000
MAX_MEMBERS = 63
MAX_HEAD = 65536
MAX_SEGMENTS = core.MAX_SEGMENTS
HEADING = re.compile(r'([A-Z]{1,2}[0-9]{1,4}[A-Z]?) *\( *(?:RNAV|RNP) *[0-9]{1,2} *\)$', re.A)
_NUMBER = r'(?:[0-9]{1,3}(?: [0-9]{3}){1,2}|[0-9]{3,5})'
_LEVEL = r'(?:FL *[0-9]{2,3}|' + _NUMBER + r' FT(?: AMSL| MSL| ALT)?|SFC|GND)'
BAND = re.compile('(' + _LEVEL + ') (' + _LEVEL + ')$', re.A | re.I)
DATED_DATUM = re.compile(r'(?:[0-9]{1,2}(?:[.][0-9]{1,2}){1,3} )?The published geographical coordinates in the ([A-Za-z][A-Za-z -]{0,79}) indicating latitude and longitude are expressed in terms of the World Geodetic System *[-–—] *1984 \(WGS-84\) geodetic reference datum[.]$', re.A)
DATUM = re.compile(r'(?:[0-9]{1,2}[.][0-9]{1,2} )?All published geographical coordinates in the ([A-Za-z][A-Za-z -]{0,79}) indicating latitude and longitude are expressed in terms of the World Geodetic System[-–—]1984 \(WGS-84\) geodetic reference datum[.]$', re.A)

class Head(Metadata):
    def __init__(self, source, *, blank_publisher=False, blank_coverage=False):
        self.blank_publisher=blank_publisher
        self.blank_coverage=blank_coverage
        self.in_head = False
        self.head_seen = 0
        self.fields = {'DC.coverage': [], 'DC.publisher': []}
        self.field_counts = {'DC.coverage': 0, 'DC.publisher': 0}
        end = source[:MAX_HEAD].lower().find('</head>')
        if end < 0:
            raise Refusal('bad-values', 'bounded original head required')
        super().__init__(source[:end + 7])
        if self.head_seen != 1 or self.in_head:
            raise Refusal('bad-values', 'complete original head required')
    def handle_endtag(self, tag):
        if tag == 'head':
            if not self.in_head:
                raise Refusal('bad-values', 'unmatched source head')
            self.in_head = False
    def handle_starttag(self, tag, attrs):
        if tag == 'head':
            self.head_seen += 1
            if self.head_seen != 1 or self.in_head:
                raise Refusal('bad-values', 'ambiguous source head')
            self.in_head = True
        if tag == 'body' or tag == 'meta' and not self.in_head:
            raise Refusal('bad-values', 'identity outside original head')
        super().handle_starttag(tag, attrs)
        if tag == 'meta':
            value = dict(attrs)
            if value.get('name') in self.fields:
                rows = self.fields[value['name']]
                self.field_counts[value['name']] += 1
                if self.field_counts[value['name']] > 8:
                    raise Refusal('bad-values', 'source identity metadata count bound')
                content = value.get('content')
                if not isinstance(content, str) or not (0 if self.blank_publisher and value['name']=='DC.publisher' or self.blank_coverage and value['name']=='DC.coverage' else 1) <= len(content) <= 120:
                    raise Refusal('bad-values', 'source metadata value bound')
                if rows and rows != [content]:
                    raise Refusal('bad-values', 'conflicting source identity metadata')
                if not rows:
                    rows.append(content)


def _dated_cover(shown):
    dates=[];numbers=[]
    for marker in re.finditer(r'Effective date:',shown):
        if dates:raise Refusal('no-amendment','ambiguous visible issue date')
        match=re.compile(r'Effective date: ([0-9]{1,2}) ([A-Z]{3}) (20[0-9]{2})(?=$|[ (),;])').match(shown,marker.start())
        if not match:raise Refusal('no-amendment','unread visible issue date')
        dates.append(match.groups())
    for marker in re.finditer(r'\bAIP AMDT\b',shown):
        if len(numbers)>=8:raise Refusal('no-amendment','cover amendment count bound')
        match=re.compile(r'AIP AMDT ([0-9]{1,3})/([0-9]{2})(?=$|[ (),;])').match(shown,marker.start())
        if not match:raise Refusal('no-amendment','unread visible amendment')
        numbers.append(match.groups())
    return dates,numbers


def identify(members, profile):
    if not isinstance(members, dict) or not isinstance(profile, dict):
        raise Refusal('bad-values', 'source members required')
    routes = members.get('routes')
    routes = [routes] if isinstance(routes, str) else routes
    if not isinstance(routes, list) or not 1 <= len(routes) <= MAX_MEMBERS:
        raise Refusal('too-many-pages', 'route member bound')
    values = [members.get(k) for k in ('cover', 'gen', 'datum', 'points')] + routes
    if any(not isinstance(s, str) or len(s) > MAX_MEMBER for s in values):
        raise Refusal('bad-values', 'source text bound')
    try:
        sizes = [len(s.encode('utf-8')) for s in values]
    except UnicodeError:
        raise Refusal('bad-values', 'invalid member text') from None
    if max(sizes) > MAX_MEMBER or sum(sizes) > MAX_TOTAL:
        raise Refusal('too-many-objects', 'source byte bound')
    box = profile.get('layout') or {}
    dated=box.get('coverStyle')=='dated-amendment'
    if box.get('coverStyle') not in ('scoped-short','dated-amendment') or box.get('routeLayout') != 'grouped-annex':
        raise Refusal('bad-values', 'closed scoped layout required')
    parts = box.get('parts')
    if not isinstance(parts, list) or not 1 <= len(parts) <= 3 or any(not isinstance(p,str) for p in parts) or len(set(parts)) != len(parts) or any(p not in ('3.1','3.2','3.3') for p in parts):
        raise Refusal('not-enr', 'closed source parts required')
    shown = ' '.join(lines_of(text_of(members['cover'])))
    owner = shown + ' ' + ' '.join(lines_of(text_of(members['gen'])))
    for key, text in (('country',shown),('publisher',owner)):
        value = profile.get(key)
        if not isinstance(value, str) or not 1 <= len(value) <= 120 or value.casefold() not in text.casefold():
            raise Refusal('not-enr', 'printed country and publisher required')
    if dated:dates,nums=_dated_cover(shown)
    else:
        dates = re.findall(r'Effective date: ([0-9]{1,2}) ([A-Z]{3}) (20[0-9]{2})(?![0-9])', shown)
        nums = re.findall(r'\bAIRAC AIP AMDT ([0-9]{1,3})/([0-9]{2})(?![0-9])', shown)
    if len(dates) != 1 or not 1 <= len(nums) <= 8 or len(set(nums)) != 1:
        raise Refusal('no-amendment', 'unambiguous printed cover issue required')
    issue = core.date_of(*dates[0])
    if not issue or nums[0][1] != issue[2:4] or int(nums[0][0]) == 0:
        raise Refusal('no-amendment', 'cover edition mismatch')
    own = Head(members['gen'])
    if own.fields['DC.coverage'] != [profile['country']] or len(own.fields['DC.publisher']) != 1:
        raise Refusal('not-enr', 'source identity metadata required')
    seen = set()
    for expected, source in [('GEN 0.1',members['gen']),('GEN 2.1',members['datum']),('ENR 4.4',members['points'])] + [(None,s) for s in routes]:
        meta = Head(source)
        same_date=meta.values==[issue]
        if dated:
            from datetime import date
            try:
                same_date=(len(meta.values)==1 and isinstance(meta.values[0],str) and re.fullmatch(r'20[0-9]{2}-[0-9]{2}-[0-9]{2}',meta.values[0]) is not None and date.fromisoformat(meta.values[0])<=date.fromisoformat(issue) and (expected!='GEN 0.1' or meta.values[0]==issue))
            except ValueError:same_date=False
        if not same_date or meta.fields != own.fields:
            raise Refusal('no-amendment', 'source identity or effective date differs')
        heads = [s for s in lines_of(text_of(source))[:40] if re.fullmatch(r'(?:GEN (?:0[.]1|2[.]1)|ENR (?:4[.]4|3[.][123]))', s)]
        if not 1 <= len(heads) <= 4 or len(set(heads)) != 1:
            raise Refusal('not-enr', 'ambiguous member section')
        heads = list(dict.fromkeys(heads))
        if expected is not None and heads != [expected] or expected is None and heads[0][4:] not in parts:
            raise Refusal('not-enr', 'member section differs')
        if expected is None:
            seen.add(heads[0][4:])
    if seen != set(parts):
        raise Refusal('not-enr', 'declared source section missing')
    area = box.get('datumArea')
    if box.get('datum') != 'WGS84' or box.get('datumRef') != 'GEN 2.1' or not isinstance(area, str) or not re.fullmatch(r'[A-Za-z][A-Za-z -]{0,79}',area):
        raise Refusal('bad-values', 'explicit datum scope required')
    from proc_html_cells import capture
    try:
        captured = capture(members['datum'].encode('utf-8'))
    except ValueError:
        raise Refusal('bad-values', 'datum source markup bound') from None
    blocks = [p['text'] for p in captured['paragraphs']] + [c['text'] for t in captured['tables'] for r in t['rows'] for c in r]
    visible = [text_of(s) for s in values]
    for source_text in visible:
        for line in lines_of(source_text):
            if re.match(r'^Datum(?:\b|[:=,])',line,re.I) and not re.fullmatch(r'Datum *[:=,]? *(?:WGS84|WGS-84)[.]?',line,re.I):
                raise Refusal('bad-values', 'unread named source datum')
        for field in re.finditer(r'\bDatum *[:=,] *([^.;\n]{1,120})',source_text,re.I):
            if field[1].strip().upper() not in ('WGS84','WGS-84'):
                raise Refusal('bad-values', 'foreign named source datum')
    all_text = ' '.join(visible)
    if re.search(r'\b(?:ED50|Pulkovo|Potsdam|local datum)\b',all_text,re.I):
        raise Refusal('bad-values', 'contradictory source datum')
    grammar=DATED_DATUM if dated else DATUM
    if not any((m := grammar.fullmatch(t)) and m[1] == area for t in blocks):
        raise Refusal('bad-values', 'scoped WGS84 statement unread')
    return {'latest': {'date':issue,'amdt':nums[0][0]+'/'+issue[:4]},'pages':1+len(routes)}


def band(text):
    match = BAND.fullmatch(text)
    if not match:
        return None, None
    values = []
    for token in match.groups():
        normalized = re.sub(r'(?<=[0-9]) (?=[0-9]{3}(?: |$))','',token.upper())
        value = core.level_ft(normalized)
        values.append(value)
    upper, lower = values
    return (lower, upper) if all(type(v) in (int,float) and math.isfinite(v) and 0 <= v <= 100000 for v in values) and lower <= upper else (None,None)


def point(text, bounds):
    positions = list(re.finditer(r'[0-9]{6}(?:[.][0-9]+)?[NS] +[0-9]{7}(?:[.][0-9]+)?[EW]',text))
    if len(positions) != 1 or positions[0].end() != len(text):
        return None
    text = re.sub(r'\( +([A-Z0-9]{2,6}) +\)',r'(\1)',text)
    text = re.sub(r'^([A-Z][A-Z0-9]{1,5}) FIR BDRY(?= [0-9]{6})',r'\1 (FIR BDRY)',text)
    if len(re.findall(r'\([A-Z0-9]{2,6}\)',text)) > 1:
        return None
    return point_of(text,bounds)


MAX_CELL = 4096
MAX_NOTES = 64
MAX_CONTEXT = 16000


def cells(row):
    result = []
    for cell in row['cells']:
        if len(cell['parts']) >= 2000:
            raise Refusal('bad-values', 'scoped cell parts bound')
        value = ' '.join(''.join(cell['parts']).split())
        if len(value) > MAX_CELL:
            raise Refusal('bad-values', 'scoped cell text bound')
        result.append(value)
    return result


def header(values):
    v = [''.join(s.upper().split()) for s in values]
    return v in [
        ['', 'SIGNIFICANTPOINTNAME', 'SIGNIFICANTPOINTCOORDINATES', '', 'REMARKS'],
        ['{RNPTYPE}', 'TRACKMAG', 'DIST(NM)', '(COP)', 'UPPERLIMITLOWERLIMIT', 'MINIMUMFLIGHTALTITUDE', 'LATERALLIMITS(NM)', 'FLSERIES', 'CONTROLLINGUNIT{AIRSPACECLASS}REMARKS'],
        ['{RNPTYPE}', 'INITIALTRACKMAG', 'GREATCIRCLEDIST(NM)', 'UPPERLIMITLOWERLIMIT', 'FLSERIES', 'CONTROLLINGUNIT{AIRSPACECLASS}REMARKS'],
        ['↓↑', '↓', '↑'],
    ]


def point_header(values):
    v = [''.join(s.upper().split()) for s in values]
    return v in [
        ['NAME-CODEDESIGNATOR','CO-ORDINATES','ATSROUTEOROTHERROUTE'],
        ['1','2','3'],
    ]
