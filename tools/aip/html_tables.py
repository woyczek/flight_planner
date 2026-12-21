"""The tables of an eAIP page, for the readers of the family PACKAGE that need the ATTRIBUTES of the rows (SOG-0743, lot B): a non-executing, bounded HTML parser, and the registry of the points of a package.

`Tables(page, classes)` gives the direct rows and cells of the tables whose `class` is one of `classes` (every table when `classes` is None): a nested table stays INSIDE its cell as text; what an amendment deleted (`class="deleted"`, `sdParams`), what is hidden (`display:none`), a script and a style are never a visible fact. Each row carries its attributes (`id`, `class`), which is what the layouts of the eAIP of the Netherlands and of Estonia say about it (the type of the row, the identifier of a point).

`cells(row)` is the text of the cells of a row. `point_of(text, bounds)` reads a point from its text (`NAME 520100N 0040000E`): the identifier is the one in brackets (a beacon) or the fix itself, the position is checked against the box of the State; the PRINTED precision is kept (a rounded coordinate and a finer one of the same point are told apart from a real conflict by `PointRegistry`).

The reader of a family chooses the tables and gives the columns a meaning; nothing here knows a State. Bounds: 128 levels of tags, 64 cells a row, 400 signs a cell, the rows of `aip.common.core.MAX_SEGMENTS`, 4000 tables a page, and a tag that the parser still holds unfinished after 4096 signs (`aip.package.feed_bounded`, SOG-0831).
"""
import math
import os
import re
import sys
from html.parser import HTMLParser

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import eaip_annexe15 as core  # noqa: E402
from aip.common import Refusal, lines_of  # noqa: E402
from aip.package import feed_bounded, text_of  # noqa: E402

_VOID = {'area', 'base', 'br', 'col', 'embed', 'hr', 'img', 'input', 'link', 'meta', 'param', 'source', 'track', 'wbr'}
MAX_DEPTH = 128
MAX_CELLS = 64
MAX_CELL = 400
MAX_PARTS = 2000
MAX_TABLES = 4000
MAX_ROWS_PAGE = 4 * core.MAX_SEGMENTS      # the rows of ALL the tables of a page together (a page of 8 MB made of empty rows)
_POS = re.compile(r'\b(\d{6}(?:\.\d+)?[NS])\s*(\d{7}(?:\.\d+)?[EW])\b', re.A)
_ID = re.compile(r'[A-Z][A-Z0-9]{1,5}\Z', re.A)
_ISSUE = re.compile(r'Effective date\s*:\s*(\d{1,2}) ([A-Z]{3}) (20\d{2})', re.A)
_AMDT = re.compile(r'(?:AMDT|Amendment)[^()]{0,90}?\(?([0-9]{1,3}/20[0-9]{2})', re.A | re.I)


class Tables(HTMLParser):
    """Direct rows and cells of the selected tables; a nested table stays inside its cell."""

    def __init__(self, page, classes=None):
        super().__init__(convert_charrefs=True)
        self.classes = classes
        self.stack = []
        self.depth = 0
        self.target = None
        self.row = None
        self.cell = None
        self.tables = []
        self.rows = 0
        feed_bounded(self, str(page))
        self.close()
        if self.target is not None:
            raise Refusal('not-enr', 'an unfinished table in the page')

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        hidden = bool(self.stack and self.stack[-1][1]) or bool({'deleted', 'sdParams'} & set((attrs.get('class') or '').split())) \
            or bool(re.search(r'display\s*:\s*none', attrs.get('style') or '', re.I)) or tag in ('script', 'style')
        if tag not in _VOID:
            self.stack.append((tag, hidden))
            if len(self.stack) > MAX_DEPTH:
                raise Refusal('bad-values', 'the page is nested too deeply')
        if tag == 'table':
            self.depth += 1
            classes = (attrs.get('class') or '').split()
            if not hidden and self.target is None and (self.classes is None or any(c in classes for c in self.classes)):
                if len(self.tables) >= MAX_TABLES:
                    raise Refusal('too-many-objects', 'too many tables in the page')
                self.target = {'attrs': attrs, 'rows': [], 'depth': self.depth}
                self.tables.append(self.target)
        if self.target and self.depth == self.target['depth']:
            if tag == 'tr':
                self.row = {'attrs': attrs, 'cells': [], 'deleted': hidden}
                self.target['rows'].append(self.row)
                self.rows += 1
                if len(self.target['rows']) > core.MAX_SEGMENTS or self.rows > MAX_ROWS_PAGE:
                    raise Refusal('too-many-objects', 'too many rows in a table or in a page')
            elif tag in ('td', 'th') and self.row is not None and len(self.row['cells']) < MAX_CELLS:
                self.cell = {'attrs': attrs, 'parts': []}
                self.row['cells'].append(self.cell)
        if self.cell is not None and not hidden and tag in ('br', 'hr', 'td', 'th') and len(self.cell['parts']) < MAX_PARTS:
            self.cell['parts'].append(' ')

    def handle_endtag(self, tag):
        if self.target and self.depth == self.target['depth']:
            if tag in ('td', 'th'):
                self.cell = None
            elif tag == 'tr':
                self.row, self.cell = None, None
            elif tag == 'table':
                self.target, self.row, self.cell = None, None, None
        if tag == 'table':
            self.depth -= 1
        if tag not in _VOID:
            for i in range(len(self.stack) - 1, -1, -1):
                if self.stack[i][0] == tag:
                    del self.stack[i:]
                    break

    def handle_data(self, text):
        if self.cell is not None and not (self.stack and self.stack[-1][1]) and len(self.cell['parts']) < MAX_PARTS:
            self.cell['parts'].append(text)


class BlockTables(Tables):
    """The same bounded capture with explicit paragraph/division boundaries."""
    def handle_starttag(self,tag,attrs):
        if tag in ('div','p'):self.handle_data(' ')
        super().handle_starttag(tag,attrs)
    def handle_endtag(self,tag):
        super().handle_endtag(tag)
        if tag in ('div','p'):self.handle_data(' ')


def cell_text(cell):
    """The text of a cell, white space reduced, cut to MAX_CELL signs."""
    return ' '.join(''.join(cell['parts']).split())[:MAX_CELL] if cell else ''


def cells(row):
    return [cell_text(c) for c in row['cells']]


def nm(a, b):
    """The great-circle distance in nautical miles between two points `{ lat, lon }`."""
    p, q = math.radians(a['lat']), math.radians(b['lat'])
    v = math.sin((q - p) / 2) ** 2 + math.cos(p) * math.cos(q) * math.sin(math.radians(b['lon'] - a['lon']) / 2) ** 2
    return 3440.065 * 2 * math.asin(min(1, math.sqrt(v)))


def point_of(text, bounds):
    """`{ id, lat, lon, precision, remarks }` of the point written in `text` (`NAME 520100N 0040000E`), or None: no position, no identifier, or a position outside `bounds` (south, north, west, east)."""
    pos = _POS.search(text)
    if not pos:
        return None
    name = text[:pos.start()].strip(' \x1e▲△∆Δ')
    beacon = re.findall(r'\(([A-Z0-9]{2,6})\)', name)
    fix = re.fullmatch(r'([A-Z][A-Z0-9]{1,5})(?:\s+\((FIR(?:/UIR)? BDRY)\))?', name)
    pid = beacon[-1] if beacon else fix[1] if fix else None
    lat, lon = core.dms(pos[1]), core.dms(pos[2])
    if not pid or lat is None or lon is None or not (bounds[0] <= lat <= bounds[1] and bounds[2] <= lon <= bounds[3]):
        return None
    quantum = [10 ** (-len(x.split('.')[1][:-1])) if '.' in x else 1 for x in pos.groups()]
    return {'id': pid, 'lat': lat, 'lon': lon, 'precision': quantum, 'remarks': 'FIR BDRY' if fix and fix[2] else ''}


def is_id(text):
    """Is this text the identifier of a point (2 to 6 capitals and digits, a capital first)?"""
    return bool(_ID.fullmatch(text))


class PointRegistry:
    """The points of a package: two printings of the same point that differ only by their precision are one point (the finer one, said); two that really differ are a CONFLICT and the point is dropped."""

    def __init__(self):
        self.points, self.conflicts, self.reconciled = {}, set(), set()

    def remember(self, pt):
        if pt is None:
            return
        old = self.points.get(pt['id'])
        if old:
            different = (old['lat'], old['lon']) != (pt['lat'], pt['lon'])
            compatible = old['precision'] != pt['precision'] and all(abs(old[k] - pt[k]) <= (old['precision'][i] + pt['precision'][i]) / 7200 + 0.000001 for i, k in enumerate(('lat', 'lon')))
            if different and not compatible:
                self.conflicts.add(pt['id'])
                return
            if different:
                self.reconciled.add(pt['id'])
            chosen = pt if sum(pt['precision']) < sum(old['precision']) else old
            remarks = '; '.join(dict.fromkeys(r for r in (old.get('remarks'), pt.get('remarks')) if r))
            if 'FIR BDRY' in remarks:
                remarks = 'FIR BDRY; ' + remarks
            self.points[pt['id']] = dict(chosen, remarks=remarks[:1000])
        else:
            self.points[pt['id']] = pt

    def settle(self, segments):
        """(points, segments) without the points in conflict and the legs that touch them; the legs hold the settled points."""
        for pid in self.conflicts:
            self.points.pop(pid, None)
        kept = [s for s in segments if s['a']['id'] not in self.conflicts and s['b']['id'] not in self.conflicts]
        for s in kept:
            s['a'], s['b'] = self.points[s['a']['id']], self.points[s['b']['id']]
        return list(self.points.values()), kept


def cover_edition(members, profile):
    """`{ latest: { date, amdt }, pages }` of a package of HTML pages, from what the cover and the page GEN print: the country and the publisher of the profile (a name printed only in a comment, a script or a hidden element is no name), `Effective date : 26 NOV 2026` and the amendment `12/2026` of the same year, then the two parts of the profile (`ENR 4.4` and `ENR <layout.parts[0]>`, 3.2 by default) in the first lines of the members `points` and `routes`. Refusal not-enr or no-amendment, with the reason in clear."""
    cover, gen, points, routes = (members.get(k) for k in ('cover', 'gen', 'points', 'routes'))
    pages = routes if isinstance(routes, list) else [routes]
    if not all(isinstance(x, str) for x in (cover, gen, points)) or not pages or not all(isinstance(r, str) for r in pages):
        raise Refusal('not-enr', 'the package does not give the members of this layout')
    shown = ' '.join(lines_of(text_of(cover)))
    owner = shown + ' ' + ' '.join(lines_of(text_of(gen)))
    if str(profile['country']).casefold() not in shown.casefold() or str(profile['publisher']).casefold() not in owner.casefold():
        raise Refusal('not-enr', 'the country or the publisher is not printed on the cover of the package')
    date, amdt = _ISSUE.search(shown), _AMDT.search(shown)
    issue = core.date_of(*date.groups()) if date else None
    if not issue or not amdt or issue[:4] != amdt[1][-4:]:
        raise Refusal('no-amendment', 'the edition of the package is unreadable')
    part = ((profile.get('layout') or {}).get('parts') or ['3.2'])[0]
    if 'ENR 4.4' not in ' '.join(lines_of(text_of(points))[:40]) or any(f'ENR {part}' not in ' '.join(lines_of(text_of(r))[:40]) for r in pages):
        raise Refusal('not-enr', 'the parts of the package are not the ENR 4.4 and the ENR ' + part)
    return {'latest': {'date': issue, 'amdt': amdt[1]}, 'pages': 1 + len(pages)}


def grid(rows, reset=None):
    """The rows of a table with their cells laid out by COLUMN: `(row, [cell or None per column])`. Only the spans that the page EXPLICITLY bounds (`rowspan` up to 10000, `colspan` up to 32, 64 columns) are expanded; a blank cell is never filled forward. `reset(row)` true: the spans pending stop (a new route). ValueError: a span that is not a number, outside the bounds, or two spans on the same column."""
    pending = {}
    for row in rows:
        if reset and reset(row):
            pending = {}
        current = {col: value[0] for col, value in pending.items()}
        pending = {col: (cell, left - 1) for col, (cell, left) in pending.items() if left > 1}
        col = 0
        for cell in row['cells']:
            while col in current:
                col += 1
            try:
                across, down = int(cell['attrs'].get('colspan') or '1'), int(cell['attrs'].get('rowspan') or '1')
            except ValueError:
                raise ValueError('unread table span') from None
            if not 1 <= across <= 32 or not 1 <= down <= 10000 or col + across > 64:
                raise ValueError('table span outside bounds')
            for i in range(col, col + across):
                if i in current:
                    raise ValueError('overlapping table spans')
                current[i] = cell
                if down > 1:
                    pending[i] = (cell, down - 1)
            col += across
        yield row, [current.get(i) for i in range(max(current, default=-1) + 1)]

