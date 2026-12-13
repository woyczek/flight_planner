"""Interleaved RNAV endpoints and own leg rows, with published series columns.

Pure interpretation only. The caller supplies texts and positioned evidence
from the same guarded original. Geometry never supplies traffic permission.
"""

DECLARATION = {'contract': 'v1', 'cases': ['aip_interleaved_rnav'], 'note': "Czech and Slovak ENR 3.2: interleaved RNAV endpoints and own leg rows, published series columns (SOG-0745 / the user's branch v3-central-enr, K860-K879)"}
import re
import unicodedata
from aip.common import Refusal, lines_of
from aip import pdf_tables as fields
from aip.native_columns import _validated, _cell

FAMILY = 'interleaved_rnav'
MAX_PAGES = 200
_HEAD = re.compile(r'ENR (3\.[123]) ?- ?([0-9]{1,3})(?: AIP .{1,100})?\Z', re.A)
_AMDT = re.compile(r'(?:AIRAC )?(?:AIP )?AMDT ([0-9]{1,4})(?:/([0-9]{2}|20[0-9]{2}))?\Z', re.A)
_COORD = re.compile(r'([0-9]{6}(?:[.,][0-9]{1,6})?[NS]) ([0-9]{7}(?:[.,][0-9]{1,6})?[EW])', re.A)
_NATIVE_COORD = re.compile(r'[0-9]{6,7}(?:[.,][0-9]{1,6})?[NSEW]\Z', re.A)
_LEG = re.compile(r'\(?RNAV ?([0-9]{1,2})\)? ([0-9]{3}|-)°? ?/ ?([0-9]{3}|-)°? ([0-9]{1,4}(?:[.,][0-9]{1,2})?) NM(?: (.{0,300}))?\Z', re.A)
_ROUTE = re.compile(r'([A-Z]{1,2}[0-9]{1,4}[A-Z]?)(?: (.{1,150}))?\Z', re.A)
_SLASH_BAND = re.compile(r'(FL ?[0-9]{2,3}) / ([0-9]{3,5} FT AMSL)', re.A)
_STACKED_BAND = re.compile(r'(FL [0-9]{3})([0-9] [0-9]{3} ft AMSL)', re.A)
EXTRA = ('nm', 'trk', 'magTracks', 'page', 'dir', 'levelDirections', 'directionEvidence')


def folded(value):
    """Compare printed proper names and vocabulary without accent differences."""
    return ''.join(c for c in unicodedata.normalize('NFKD', value) if not unicodedata.combining(c)).casefold()


def identify(texts, profile):
    """Require owned, sequential numbered pages and their printed amendments."""
    if not isinstance(texts, (list, tuple)) or not texts or any(not isinstance(t, str) for t in texts):
        raise Refusal('not-enr', 'no readable pages')
    if len(texts) > MAX_PAGES or any(len(t) > 200000 for t in texts):
        raise Refusal('too-many-pages', 'page bounds exceeded')
    amendments = []; part = None
    for number, text in enumerate(texts, 1):
        lines = lines_of(text); header = folded(' '.join(lines[:8]))
        if 'aip' not in header or any(folded(profile[k]) not in header for k in ('country', 'publisher')):
            raise Refusal('not-enr', 'printed country or publisher differs')
        heads = []
        for line in lines[:8]:
            before, sep, after = line.partition('ENR ')
            if sep and (match := _HEAD.fullmatch('ENR ' + after)):
                heads.append(match)
        if len(heads) != 1 or int(heads[0][2]) != number or part and part != heads[0][1]:
            raise Refusal('not-enr', 'missing, repeated or nonsequential ENR page')
        part = heads[0][1]; dates = set(); numbers = set()
        for line in lines[-10:]:
            if match := fields.DATE.fullmatch(line):
                year = int(match[3]); year += 2000 if year < 100 else 0
                if day := fields.core.date_of(match[1], match[2], year):
                    dates.add(day)
            if match := _AMDT.fullmatch(line):
                year = int(match[2]) if match[2] else None
                if year is not None:
                    year += 2000 if year < 100 else 0
                numbers.add(match[1].zfill(3) + ('/' + str(year) if year else ''))
        if len(dates) != 1 or len(numbers) != 1:
            raise Refusal('no-amendment', 'page date or amendment unreadable')
        amendments.append({'page': number, 'date': next(iter(dates)), 'amdt': next(iter(numbers))})
    latest = max(amendments, key=lambda a: (a['date'], a['amdt']))
    return {'part': part, 'pages': len(texts), 'amendments': amendments, 'latest': {k: latest[k] for k in ('date', 'amdt')}}


def settings(profile):
    """Validate bounded flat parameters before any geometry or native scan."""
    layout = profile.get('layout') or {}; box = layout.get('bounds')
    if not isinstance(box, list) or len(box) != 4 or any(type(v) is not int for v in box) or not -90 <= box[0] < box[1] <= 90 or not -180 <= box[2] < box[3] <= 180:
        raise Refusal('bad-values', 'invalid coordinate bounds')
    for key in ('pointMarkers',):
        values = layout.get(key, [])
        if not isinstance(values, list) or len(values) > 4 or any(type(v) is not int or not 1 <= v <= 100000 for v in values):
            raise Refusal('bad-values', 'invalid reporting markers')
    for key in ('sourceTags', 'oddWords', 'evenWords'):
        values = layout.get(key, [])
        if not isinstance(values, list) or len(values) > 16 or any(not isinstance(v, str) or not 1 <= len(v) <= 40 for v in values):
            raise Refusal('bad-values', 'invalid source vocabulary')
    odd, even = layout.get('oddWords'), layout.get('evenWords')
    if not odd or not even or [folded(v) for v in odd] == [folded(v) for v in even] or layout.get('directionMode') != 'series-by-direction' or layout.get('bandFormat') not in ('slash', 'stacked'):
        raise Refusal('bad-values', 'missing or ambiguous direction vocabulary or band format')
    if type(layout.get('routeTotals', False)) is not bool:
        raise Refusal('bad-values', 'invalid route declaration rule')
    return layout


def endpoint(lines, index, match, layout):
    """Read an adjacent compact coordinate pair and its explicitly named fix."""
    prefix = lines[index][:match.start()].strip()
    names = [prefix] if prefix else []
    if not prefix or prefix.startswith('('):
        names = lines[max(0, index - 3):index] + names
    marks = ''.join(chr(n) for n in layout.get('pointMarkers', []))
    clean = []
    for value in names:
        value = value.lstrip(marks).strip() if marks else value
        for tag in layout.get('sourceTags', []):
            value = value.replace('*' + tag, '')
        clean.append(' '.join(value.split()))
    ident = None
    for count in range(1, min(4, len(clean)) + 1):
        value = ' '.join(clean[-count:]); ident = fields.identity(value)
        before, sep, code = value.rstrip(')').rpartition('(')
        if ident is None and value.endswith(')') and sep and fields.BEACON.fullmatch(code) and before.rstrip().endswith(('VOR/DME', 'DME', 'VOR', 'NDB')):
            ident = code
        if ident:
            break
    return fields.position(ident, match[1].replace(',', '.'), match[2].replace(',', '.'), layout['bounds'])


def own_leg(line, page, layout=None):
    """Read only an anchored RNAV row, never a VOR reference or route total."""
    match = _LEG.fullmatch(line)
    if not match:
        return None
    tracks = [int(v) for v in match.groups()[1:3] if v != '-']; distance = float(match[4].replace(',', '.'))
    if not tracks or any(v > 360 for v in tracks) or not 0 < distance <= fields.MAX_NM:
        return None
    band = (_SLASH_BAND if (layout or {}).get('bandFormat') == 'slash' else _STACKED_BAND).match(match[5] or '')
    upper = lower = None
    if band:
        upper = fields.core.level_ft(band[1])
        lower = fields.core.level_ft(band[2].replace(' ', '').upper())
        if lower is None or upper is None or lower > upper:
            lower = upper = None
    return {'nm': distance, 'trk': tracks[0], 'magTracks': tracks, 'page': page, 'lower': lower, 'upper': upper}


def anchor(page, point, bounds):
    """Require one named native endpoint with both matching printed coordinates."""
    words = page['words']; candidates = [w for w in words if w['text'].strip('()') == point['id'] and bounds[0] <= w['x0'] <= bounds[1]]
    explicit = [w for w in candidates if w['text'] == '(' + point['id'] + ')']
    if explicit:
        candidates = explicit
    if len(candidates) != 1:
        return None
    word = candidates[0]
    near = [w for w in words if bounds[0] <= w['x0'] <= bounds[1] and word['top'] - 16 <= w['top'] <= word['bottom'] + 24]
    if len(near) > 80:
        return None
    values = [(w['text'][-1], fields.core.dms(w['text'].replace(',', '.'))) for w in near if _NATIVE_COORD.fullmatch(w['text'])]
    if all(any(h in hemis and v is not None and abs(v - point[key]) < .000001 for h, v in values) for key, hemis in (('lat', 'NS'), ('lon', 'EW'))):
        return word
    return None


def native_layout(page, layout):
    """Locate the unique printed series header and derive the page translation."""
    keys = ('directionColumns', 'directionAnchor', 'pointWindow', 'routeWindow', 'distanceColumn')
    sizes = (4, 3, 2, 2, 2)
    for key, size in zip(keys, sizes):
        value = layout.get(key)
        if not isinstance(value, list) or len(value) != size or any(type(v) is not int or not 0 <= v <= 100000 for v in value):
            return None
    reference, top, bottom = layout['directionAnchor']
    heads = [w for w in page['words'] if w['text'] == layout.get('directionHeader') and top <= w['top'] <= bottom]
    if not heads or len(heads) > 8:
        return None
    offset = (heads[0]['x0'] + heads[0]['x1']) / 2 - reference / 100
    if abs(offset) > 80 or any(abs((w['x0'] + w['x1']) / 2 - reference / 100 - offset) > .5 for w in heads):
        return None
    return offset, heads


def series(words, layout):
    """Accept only declared complete bilingual series, or an explicit dash."""
    tokens = [folded(w['text']) for w in sorted(words, key=lambda w: (round(w['top'] / 2), w['x0']))]
    tokens = [v for v in tokens if v != '/']
    if tokens == ['-']:
        return set()
    for label, key in (('odd', 'oddWords'), ('even', 'evenWords')):
        expected = [folded(v) for v in layout.get(key, [])]
        if expected and tokens == expected:
            return {label}
    return None


def native_band(page, layout, offset, y, top, bottom):
    """Read two explicit limit lines; a third minimum altitude is not a limit."""
    bounds = layout.get('bandColumn')
    if not isinstance(bounds, list) or len(bounds) != 2 or any(type(v) is not int or not 0 <= v <= 4000 for v in bounds) or bounds[0] >= bounds[1]:
        return None
    # The upper and lower limits may themselves have a separating rule. Use
    # the verified endpoint interval, rather than one half of that fraction.
    words = [w for w in page['words'] if bounds[0] + offset <= (w['x0'] + w['x1']) / 2 <= bounds[1] + offset and max(top, y - 16) <= (w['top'] + w['bottom']) / 2 <= min(bottom, y + 16)]
    if not 1 <= len(words) <= 24:
        return None
    rows = []
    for w in sorted(words, key=lambda w: (w['top'], w['x0'])):
        if not rows or abs(rows[-1][0] - w['top']) > 2:
            rows.append((w['top'], [w]))
        else:
            rows[-1][1].append(w)
    values = [' '.join(w['text'] for w in sorted(row, key=lambda w: w['x0'])) for _, row in rows]
    if layout['bandFormat'] == 'slash':
        parts = values[0].split(' / ')
    else:
        parts = values if len(values) == 2 else []
    if len(parts) != 2:
        return None
    levels = [fields.core.level_ft(value.replace(' ', '').upper()) for value in parts]
    if all(type(v) in (int, float) and 0 <= v <= 66000 for v in levels) and levels[1] <= levels[0]:
        return levels[1], levels[0]
    return None


def directions(segments, native, layout):
    """Bind ruled cruising cells to verified endpoints and their own distance row."""
    budget = [{'page': leg[key]} for leg in segments for key in ('page', '_startPage', '_endPage')]
    pages = {p['page']: p for p in _validated(native, budget)}; known = 0
    for leg in segments:
        page = pages.get(leg['page']); config = native_layout(page, layout) if page else None
        if config is None:
            continue
        offset, heads = config; bounds = [x + offset for x in layout['pointWindow']]
        start_page = pages.get(leg['_startPage']); end_page = pages.get(leg['_endPage'])
        endpoints = []
        for p, point in ((start_page, leg['a']), (end_page, leg['b'])):
            position = native_layout(p, layout) if p else None
            endpoints.append(anchor(scoped(p, leg['route'], layout, position[0]), point, [x + position[0] for x in layout['pointWindow']]) if position else None)
        a, b = endpoints
        if not a or not b:
            continue
        # A repeated point on another route is deliberately ambiguous: it does
        # not authorise borrowing that route's direction cell.
        top = a['bottom'] if leg['_startPage'] == leg['page'] else max(w['bottom'] for w in heads) + 10
        bottom = b['top'] if leg['_endPage'] == leg['page'] else page['height'] - 45
        left, right = [x + offset for x in layout['distanceColumn']]
        distances = [w for w in page['words'] if left <= w['x0'] <= right and top < w['top'] < bottom and fields.NUMBER.fullmatch(w['text'].replace(',', '.')) and abs(float(w['text'].replace(',', '.')) - leg['nm']) < .001]
        if len(distances) != 1:
            continue
        y = (distances[0]['top'] + distances[0]['bottom']) / 2; columns = []; flows = {}; unsupported = False
        if leg['lower'] is None and (band := native_band(page, layout, offset, y, top, bottom)):
            leg['lower'], leg['upper'] = band
        for flow, cell in zip(('F', 'B'), (layout['directionColumns'][:2], layout['directionColumns'][2:])):
            left, right = [x + offset for x in cell]
            if left >= right:
                unsupported = True; break
            words = _cell(page, left, right, y, top, bottom)
            value = series(words, layout)
            # A genuinely empty opposite cell is permitted only alongside a
            # positively read permission; it never creates that permission.
            if not words:
                value = set()
            if value is None:
                unsupported = True; break
            if value:
                flows[flow] = sorted(value)
            columns.append({'column': flow, 'page': page['page'], 'boundsPdf': [left, right], 'words': words})
        if not unsupported and flows:
            leg.update(dir='FB' if len(flows) == 2 else next(iter(flows)), levelDirections=flows,
                       directionEvidence={'method': 'published-ruled-PDF-columns', 'page': page['page'], 'reference': 'printed-route-point-order', 'columns': columns, 'header': heads})
            known += 1
    return known


def scoped(page, route, layout, offset):
    """Keep the named route's native body, excluding other routes on that page."""
    left, right = [x + offset for x in layout['routeWindow']]
    heads = [w for w in page['words'] if fields.ROUTE.fullmatch(w['text']) and left <= w['x0'] <= right]
    own = [w for w in heads if w['text'] == route]
    if len(own) == 1:
        top = own[0]['top']; bottom = min((w['top'] for w in heads if w['top'] > top + 1), default=page['height'])
        return dict(page, words=[w for w in page['words'] if top <= w['top'] < bottom])
    return page if not own else dict(page, words=[])


def read(texts, profile, *, native=None):
    """Read interleaved rows, preserving barriers and refusing invented permission."""
    info = identify(texts, profile); layout = settings(profile)
    if info['part'] not in layout.get('parts', ['3.2']):
        raise Refusal('not-routes', 'the printed part is outside the profile')
    points = {}; conflicts = set(); segments = []; previous = pending = route = None; unjoined = 0; rows = 0
    for page, text in enumerate(texts, 1):
        lines = lines_of(text)
        for index, line in enumerate(lines):
            heading = _ROUTE.fullmatch(line)
            next_lines = lines[index + 1:index + 5]
            point_follows = bool(next_lines) and (any(next_lines[0].startswith(chr(n)) for n in layout.get('pointMarkers', [])) or not layout.get('pointMarkers') and any(_COORD.search(v) for v in next_lines))
            if heading and (not layout.get('routeTotals') and not heading[2] and point_follows or layout.get('routeTotals') and any(v.startswith('Total DIST:') for v in next_lines)):
                if pending:
                    unjoined += 1
                route = heading[1]; previous = pending = None
                continue
            if line.startswith(('RNAV ', '(RNAV')):
                rows += 1
                if pending:
                    unjoined += 1; previous = None
                pending = own_leg(line, page, layout) if previous and route else None
                if pending is None:
                    unjoined += 1
                continue
            match = _COORD.search(line)
            if match:
                here = endpoint(lines, index, match, layout); fields.remember(points, conflicts, here)
                if pending:
                    if fields.valid_leg(previous, here, pending):
                        segments.append(dict(pending, route=route, a=previous, b=here, _startPage=previous['_page'], _endPage=page))
                    else:
                        unjoined += 1
                previous = dict(here, _page=page) if here else None; pending = None
            elif any(line.startswith(chr(n)) for n in layout.get('pointMarkers', [])):
                # Do not see through another marker to borrow its coordinate.
                following = []
                for value in lines[index + 1:index + 5]:
                    if value.startswith(('RNAV ', '(RNAV')) or any(value.startswith(chr(n)) for n in layout.get('pointMarkers', [])):
                        break
                    following.append(value)
                if not any(_COORD.search(v) for v in following):
                    previous = pending = None
        if not any(_COORD.search(line) or line.startswith(('RNAV ', '(RNAV')) for line in lines):
            previous = pending = route = None
    if pending:
        unjoined += 1
    got = fields.finish(points, conflicts, segments, unjoined)
    for point in got['points']:
        point.pop('_page', None)
    known = directions(got['segments'], native, layout)
    got['extra'] = EXTRA
    got['stats'].update(direction_read=known, direction_unknown=len(got['segments']) - known, published_leg_rows=rows)
    for leg in got['segments']:
        leg['a'].pop('_page', None); leg['b'].pop('_page', None)
        for key in EXTRA:
            leg.setdefault(key, None)
    return got
