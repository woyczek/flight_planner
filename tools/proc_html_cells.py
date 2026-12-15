"""Bounded native HTML cell capture, independent of publisher and procedure kind.
READS: supplied original UTF-8 HTML bytes.
WRITES: none; returns source capture, not an AeroDB product.
"""
import re
from html.parser import HTMLParser

MAX_BYTES = 2000000
MAX_TAGS = 40000
MAX_ENTITIES = 40000
MAX_TAG = 4096
MAX_TABLES = 256
MAX_ROWS = 4096
MAX_CELLS = 16384
MAX_TEXT = 4000
MAX_DEPTH = 64


def preflight(body):
    if not isinstance(body, bytes) or not 1 <= len(body) <= MAX_BYTES:
        raise ValueError('HTML byte bound')
    text = body.decode('utf-8-sig', errors='strict')
    if '\x00' in text or text.count('<') > MAX_TAGS or text.count('&') > MAX_ENTITIES:
        raise ValueError('HTML markup bound')
    start = None
    quote = None
    for i, char in enumerate(text):
        if start is None:
            if char == '<':
                start, quote = i, None
        else:
            if i - start + 1 > MAX_TAG:
                raise ValueError('HTML tag bound')
            if quote:
                if char == quote:
                    quote = None
            elif char in ('"', "'"):
                quote = char
            elif char == '<':
                raise ValueError('HTML unfinished tag')
            elif char == '>':
                start = None
    if start is not None or re.search(r'<!\s*ENTITY', text, re.I):
        raise ValueError('HTML unfinished or entity declaration')
    return text


def clean(text):
    return ' '.join(text.split())


class Capture(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack = []
        self.elements = []
        self.tables = []
        self.paragraphs = []
        self.metadata = []
        self.heading = ''
        self.headings = []
        self.blocks = []
        self.divs = []
        self.rows = 0
        self.cells = 0
        self.serial = 0

    def handle_starttag(self, tag, attrs):
        if len(attrs) > 24 or any(len(k) > 80 or v is not None and len(v) > 2000 for k, v in attrs):
            raise ValueError('HTML attribute bound')
        if len({k for k, _ in attrs}) != len(attrs):
            raise ValueError('HTML duplicate attribute')
        attrs = dict(attrs)
        if tag not in ('area', 'base', 'br', 'col', 'embed', 'hr', 'img', 'input', 'link', 'meta', 'param', 'source', 'track', 'wbr'):
            if len(self.elements) >= MAX_DEPTH:
                raise ValueError('HTML depth bound')
            self.elements.append(tag)
        if tag in ('div', 'table') and self.divs:
            self.divs[-1]['nested'] = True
            self.divs[-1]['text'] = []
        if tag == 'div':
            self.divs.append({'text': [], 'length': 0, 'nested': False, 'at': list(self.getpos())})
        if tag == 'meta':
            if len(self.metadata) >= 128:
                raise ValueError('HTML metadata bound')
            self.metadata.append({'name': attrs.get('name'), 'content': attrs.get('content'), 'at': list(self.getpos())})
        if tag in ('h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'p'):
            self.blocks.append({'tag': tag, 'text': [], 'length': 0, 'at': list(self.getpos())})
        if tag == 'table':
            if self.serial >= MAX_TABLES or len(self.stack) >= 8:
                raise ValueError('HTML table bound')
            self.serial += 1
            self.stack.append({'table': self.serial, 'heading': self.heading, 'at': list(self.getpos()), 'rows': [], 'nested': False})
            if len(self.stack) > 1:
                self.stack[-2]['nested'] = True
        if tag == 'tr' and self.stack:
            table = self.stack[-1]
            if 'row' in table:
                raise ValueError('HTML nested row')
            self.rows += 1
            if self.rows > MAX_ROWS:
                raise ValueError('HTML row bound')
            table['row'] = []
        if tag in ('td', 'th') and self.stack:
            table = self.stack[-1]
            if 'row' not in table or 'cell' in table:
                raise ValueError('HTML orphan/nested cell')
            self.cells += 1
            if self.cells > MAX_CELLS:
                raise ValueError('HTML cell bound')
            spans = {}
            for key, limit in [('rowspan', 512), ('colspan', 32)]:
                value = attrs.get(key, '1')
                if not re.fullmatch(r'[1-9][0-9]{0,2}', value) or int(value) > limit:
                    raise ValueError('HTML span bound')
                spans[key] = int(value)
            table['cell'] = {**spans, 'at': list(self.getpos()), 'text': [], 'length': 0}
        if tag == 'br':
            self.handle_data(' ')

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if self.elements and self.elements[-1] == tag:
            self.handle_endtag(tag)

    def handle_data(self, data):
        if 'script' in self.elements or 'style' in self.elements:
            return
        if self.divs and not self.divs[-1]['nested']:
            block = self.divs[-1]
            block['length'] += len(data)
            if block['length'] > MAX_TEXT:
                raise ValueError('HTML prose text bound')
            block['text'].append(data)
        for block in self.blocks:
            block['length'] += len(data)
            if block['length'] > MAX_TEXT:
                raise ValueError('HTML block text bound')
            block['text'].append(data)
        if self.stack and 'cell' in self.stack[-1]:
            cell = self.stack[-1]['cell']
            cell['length'] += len(data)
            if cell['length'] > MAX_TEXT:
                raise ValueError('HTML cell text bound')
            cell['text'].append(data)

    def handle_endtag(self, tag):
        if tag == 'div':
            if not self.divs:
                raise ValueError('HTML unclosed prose block')
            block = self.divs.pop()
            if not block['nested'] and clean(''.join(block['text'])):
                if len(self.paragraphs) >= 4096:
                    raise ValueError('HTML paragraph bound')
                self.paragraphs.append({'text': clean(''.join(block['text'])), 'at': block['at']})
        if tag in ('h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'p'):
            if not self.blocks or self.blocks[-1]['tag'] != tag:
                raise ValueError('HTML unclosed text block')
            block = self.blocks.pop()
            block = {'text': clean(''.join(block['text'])), 'at': block['at']}
            if tag == 'p':
                if len(self.paragraphs) >= 4096:
                    raise ValueError('HTML paragraph bound')
                self.paragraphs.append(block)
            else:
                self.heading = block['text']
                self.headings.append(block)
        if tag in ('td', 'th') and self.stack:
            table = self.stack[-1]
            if 'cell' not in table:
                raise ValueError('HTML unowned cell close')
            cell = table.pop('cell')
            cell.pop('length')
            cell['text'] = clean(''.join(cell['text']))
            table['row'].append(cell)
        if tag == 'tr' and self.stack:
            table = self.stack[-1]
            if 'cell' in table or 'row' not in table:
                raise ValueError('HTML unclosed row')
            table['rows'].append(table.pop('row'))
        if tag == 'table':
            if not self.stack or 'cell' in self.stack[-1] or 'row' in self.stack[-1]:
                raise ValueError('HTML unclosed table')
            self.tables.append(self.stack.pop())
        if tag not in ('area', 'base', 'br', 'col', 'embed', 'hr', 'img', 'input', 'link', 'meta', 'param', 'source', 'track', 'wbr'):
            if not self.elements or self.elements.pop() != tag:
                raise ValueError('HTML unbalanced elements')


def capture(body):
    parser = Capture()
    parser.feed(preflight(body))
    parser.close()
    if parser.stack or parser.elements or parser.blocks:
        raise ValueError('HTML incomplete document')
    return {'tables': sorted(parser.tables, key=lambda t: t['table']), 'paragraphs': parser.paragraphs, 'metadata': parser.metadata, 'headings': parser.headings}


def lattice(table):
    """Expand only explicit cells; spans may not overlap, overrun or leave holes."""
    if table['nested'] or not table['rows']:
        raise ValueError('nested/empty HTML grid')
    grid = [{} for _ in table['rows']]
    for r, row in enumerate(table['rows']):
        col = 0
        for cell in row:
            while col in grid[r]:
                col += 1
            rs, cs = cell['rowspan'], cell['colspan']
            if col + cs > 32 or r + rs > len(grid):
                raise ValueError('HTML span outside grid')
            for y in range(r, r + rs):
                for x in range(col, col + cs):
                    if x in grid[y]:
                        raise ValueError('HTML overlapping span')
                    grid[y][x] = {'owner': [r, col], 'cell': cell}
            col += cs
    width = max((max(row, default=-1) + 1 for row in grid), default=0)
    if not width or any(set(row) != set(range(width)) for row in grid):
        raise ValueError('HTML missing physical cell')
    return [[row[c] for c in range(width)] for row in grid]
