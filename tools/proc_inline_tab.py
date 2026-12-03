"""Pure reader of serial coding tables with the route in the first IF row.

The layout is the published one of an inline coding table; no State or file selects the parser.
Input is coordinate-ordered text rows, not a PDF, path or network response.
No common importer/registry is changed here. Positions remain unresolved until
an owner supplies the independently printed waypoint coordinate list.
"""
import re

MAX_ROWS = 10000
MAX_CHARS = 1000000
_START = re.compile(r"^(?P<seq>[0-9]{3})\s+(?:(?P<name>[A-Z]{2,6}\s+[0-9][A-Z])\s+)?(?P<leg>[A-Z]{2})\s+(?P<id>[A-Z][A-Z0-9]{1,5})\s+(?P<rest>.+)$")
_TRUE = re.compile(r"\(\s*([0-9]{3}(?:\.[0-9]+)?)\s*°\s*T\s*\)")
_MAG = re.compile(r"(?<![0-9.])([0-9]{3})\s*°(?!\s*[EW])")
_VAR = re.compile(r"([0-9]{1,2}(?:\.[0-9]+)?)\s*°\s*([EW])")


def detect(rows):
    if not isinstance(rows, (list, tuple)) or any(not isinstance(r, str) for r in rows):
        return False
    if len(rows) > MAX_ROWS or sum(map(len, rows)) > MAX_CHARS:
        return False
    text = ' '.join(rows).lower()
    return all(s in text for s in ('serial', 'path descriptor', 'waypoint name', 'flyover', 'magnetic variation', 'turn direction', 'nav spec', 'course', 'distance', 'altitude', 'speed'))


def _leg(row):
    from proc_layouts import PATH_TERMINATORS, TAB_NOMATCH, _tab_alt
    m = _START.fullmatch(row)
    if not m or m['leg'] not in PATH_TERMINATORS:
        raise ValueError('unread coding row')
    rest = m['rest']
    true, mag = _TRUE.findall(rest), []
    rest = _TRUE.sub(' ', rest)
    mag = _MAG.findall(rest)
    rest = _MAG.sub(' ', rest)
    variation = list(_VAR.finditer(rest))
    if len(variation) != 1 or len(true) > 1 or len(mag) > 1:
        raise ValueError('ambiguous course or variation')
    if bool(true) != bool(mag) or any(not 0 <= float(v) <= 360 for v in true + mag):
        raise ValueError('invalid course pair')
    if m['leg'] != 'IF' and not true:
        raise ValueError('missing published course pair')
    v = variation[0]
    if float(v[1]) > 30:
        raise ValueError('invalid variation')
    prefix = ''.join(rest[:v.start()].split())
    # The published empty course cell may abut the empty flyover cell.
    if not re.fullmatch(r'-+|Y-*', prefix):
        raise ValueError('unread flyover or course cell')
    empty = len(prefix) - (2 if m['leg'] == 'IF' and not true else 1)
    if empty < 0:
        raise ValueError('missing empty course cell')
    tail = rest[v.end():].strip()
    # Some fonts emit one glyph at a time in the distance cell. Only that
    # leading numeric cell is joined; no arbitrary numbers are concatenated.
    distance = re.match(r'^([0-9](?:[0-9 .]*[0-9])?)(?=\s+[-LR+]|$)', tail)
    if distance:
        number = distance[1].replace(' ', '')
        if not re.fullmatch(r'[0-9]{1,3}(?:\.[0-9]{1,2})?', number):
            raise ValueError('unread distance')
        tail = number + ' ' + tail[distance.end():]
    tail = re.sub(r'-{2,}', lambda m: ' '.join(m[0]), tail)
    tail = re.sub(r'\bIAF(?=[+-][0-9])', 'IAF ', tail)
    # A note can be placed before an altitude by the PDF's glyph order. It
    # cannot select a numeric column; only this exact published role is moved.
    role = bool(re.search(r'\bIAF\b', tail))
    tail = re.sub(r'\bIAF\b', '', tail)
    tail = re.sub(r'\bRNAV\s+1\b', '', tail)
    tail += ' -' * empty
    if role:
        tail += ' IAF'
    parts = tail.split(None, 4)
    if len(parts) != 5:
        raise ValueError('missing coding cells')
    nm, turn, alt, speed, remark = parts
    if turn not in ('-', 'L', 'R'):
        raise ValueError('unread turn')
    if nm != '-' and not re.fullmatch(r'[0-9]{1,3}(?:\.[0-9]{1,2})?', nm):
        raise ValueError('invalid distance syntax')
    distance = None if nm == '-' else float(nm)
    if distance is not None and not 0 < distance <= 300:
        raise ValueError('invalid distance')
    altitude = None if alt == '-' else _tab_alt(alt)
    if alt != '-' and (altitude is None or altitude is TAB_NOMATCH):
        raise ValueError('unread altitude')
    limit = None
    if speed != '-':
        if not re.fullmatch(r'[+-][0-9]{2,3}', speed) or not 50 <= int(speed[1:]) <= 400:
            raise ValueError('unread speed semantics')
        limit = {'type': 'min' if speed[0] == '+' else 'max', 'kt': int(speed[1:])}
    return dict(seq=int(m['seq']), leg=m['leg'], id=m['id'], lat=None, lon=None,
                magneticVariation=float(v[1]) * (-1 if v[2] == 'W' else 1),
                over=prefix.startswith('Y'), crs=float(mag[0]) if mag else None,
                true=float(true[0]) if true else None, nm=distance,
                turn=None if turn == '-' else turn, alt=altitude,
                kt=limit['kt'] if limit else None, speed=limit,
                remark=('IAF ' + re.sub(r'\bIAF\b', '', remark).strip()).strip() if role else remark,
                sourceRow=row), m['name']


def parse(rows, kind_hint=None):
    from proc_layouts import PATH_TERMINATORS
    if not detect(rows):
        return {'kind': 'MIXED', 'tables': [], 'warnings': ['unrecognized or oversized serial coding page']}
    text = ' '.join(rows)
    kinds = [k for k, token in [('STAR', 'STANDARD ARRIVAL'), ('SID', 'STANDARD DEPARTURE')] if token in text.upper()]
    if not kinds and kind_hint in ('SID', 'STAR'):
        kinds = [kind_hint]
    if len(kinds) != 1 or kind_hint not in (None, kinds[0]):
        return {'kind': 'MIXED', 'tables': [], 'warnings': ['ambiguous procedure kind']}
    runways = list(dict.fromkeys(re.findall(r'\bRWY\s+([0-9]{2}[LRC]?)\b', text.upper())))
    blocks, current = [], None
    for raw in rows:
        row = ' '.join(raw.replace('−', '-').replace('—', '-').split())
        start = _START.fullmatch(row)
        if start and start['name']:
            current = {'name': start['name'], 'rows': [], 'bad': []}
            blocks.append(current)
        if current is None:
            continue
        if re.match(r'^[0-9]{3}\s', row):
            current['rows'].append([row])
        elif re.match(r'^(?:[0-9]{1,4}\s+)?(?:' + '|'.join(sorted(PATH_TERMINATORS)) + r')\s+[A-Z][A-Z0-9]{1,5}\b', row):
            current['bad'].append('orphan coding row')
        elif current['rows']:
            current['rows'][-1].append(row)
    tables, warnings = [], []
    for block in blocks:
        legs, errors = [], list(block['bad'])
        for chunks in block['rows']:
            row = ' '.join(chunks)
            try:
                leg, _ = _leg(row)
                legs.append(leg)
            except (ValueError, OverflowError):
                errors.append('unread coding row')
        if not legs or legs[0]['leg'] != 'IF' or [l['seq'] for l in legs] != list(range(10, 10 * len(legs) + 1, 10)):
            errors.append('missing, duplicate or reordered serial row')
        if errors:
            warnings.append(block['name'] + ': NON retained; ' + str(len(errors)) + ' unread/invalid row condition(s)')
            continue
        tables.append({'title': block['name'], 'kind': kinds[0], 'name': block['name'],
                       'runways': runways, 'transition': None, 'legs': legs,
                       'navigationSpecifications': sorted(set(re.findall(r'\bRNAV\s+1\b', ' '.join(' '.join(chunks) for chunks in block['rows']))))})
    if not blocks:
        warnings.append('no named IF coding block')
    return {'kind': 'MIXED', 'tables': tables, 'warnings': warnings}


def parse_cells(rows, kind, runways=()):
    """Pure 13-column variant, when the caller has measured native cell boxes.

    Physical cells make glyph spaces unambiguous: only typed cells are compacted,
    never remarks. Raw cells are retained. The whole block is refused on a gap.
    """
    if (kind not in ('SID', 'STAR') or not isinstance(rows, (list, tuple)) or len(rows) > MAX_ROWS
            or any(not isinstance(r, (list, tuple)) or len(r) != 13 or any(not isinstance(v, str) for v in r) for r in rows)
            or sum(len(v) for r in rows for v in r) > MAX_CHARS
            or not isinstance(runways, (list, tuple)) or len(runways) > 8
            or any(not isinstance(r, str) or not re.fullmatch(r'[0-9]{2}[LRC]?', r) for r in runways)):
        return {'kind': 'MIXED', 'tables': [], 'warnings': ['invalid native coding cells']}
    blocks, current, warnings = [], None, []
    for raw in rows:
        cells = [''.join(v.split()) if i != 11 else ' '.join(v.split()) for i, v in enumerate(raw)]
        name = re.fullmatch(r'([A-Z]{2,6})([0-9][A-Z])', cells[1])
        if cells[1]:
            current = {'name': name[1] + ' ' + name[2] if name else cells[1], 'legs': [], 'bad': [], 'spec': set()}
            blocks.append(current)
            if not name or cells[0] != '010' or cells[2] != 'IF':
                current['bad'].append('invalid named first IF row')
        if current is None:
            warnings.append('orphan native coding row')
            continue
        seq, _, term, ident, fly, course, variation, distance, turn, alt, speed, remark, nav = cells
        line = ' '.join((seq, term, ident, fly, course, variation, distance, turn, alt, speed, remark or '-'))
        try:
            leg, _ = _leg(line)
            leg['sourceCells'] = list(raw)
            current['legs'].append(leg)
        except (ValueError, OverflowError):
            current['bad'].append('unread native cell')
        if nav and nav != '-':
            current['spec'].add(nav)
    tables = []
    for block in blocks:
        legs = block['legs']
        if not legs or legs[0]['leg'] != 'IF' or [l['seq'] for l in legs] != list(range(10, len(legs) * 10 + 1, 10)):
            block['bad'].append('missing or reordered serial row')
        if block['bad']:
            warnings.append(block['name'][:60] + ': NON retained; ' + str(len(block['bad'])) + ' native cell condition(s)')
        else:
            tables.append({'title': block['name'], 'name': block['name'], 'kind': kind,
                           'runways': list(runways), 'transition': None, 'legs': legs,
                           'navigationSpecifications': sorted(block['spec'])})
    return {'kind': 'MIXED', 'tables': tables, 'warnings': warnings}
